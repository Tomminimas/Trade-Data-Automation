Attribute VB_Name = "module_upload"
' Trade Data Upload Module
' This module provides functionality to upload trade data from Excel to the Trade Data Automation API
' 
' Author: Trade Data Automation System
' Version: 1.0.0
' Date: 2024

Option Explicit

' API Configuration
Private Const API_BASE_URL As String = "http://localhost:8000/api/v1"
Private Const API_ENDPOINT As String = "/trades/bulk"
Private Const TIMEOUT_SECONDS As Integer = 30

' Required column names for trade data
Private Const REQUIRED_COLUMNS As String = "execution_ts,symbol,side,quantity,price,broker,trader"

' Main function to upload trades from the current worksheet
Public Sub UploadTrades()
    Dim ws As Worksheet
    Dim lastRow As Long
    Dim lastCol As Long
    Dim dataRange As Range
    Dim tradesData As String
    Dim response As String
    Dim result As Object
    
    ' Get the active worksheet
    Set ws = ActiveSheet
    
    ' Find the last row and column with data
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    lastCol = ws.Cells(1, ws.Columns.Count).End(xlToLeft).Column
    
    ' Check if we have data
    If lastRow < 2 Then
        MsgBox "No data found in the worksheet. Please ensure you have at least one row of trade data.", vbExclamation, "No Data"
        Exit Sub
    End If
    
    ' Validate data structure
    If Not ValidateDataStructure(ws, lastRow, lastCol) Then
        Exit Sub
    End If
    
    ' Get the data range (excluding header row)
    Set dataRange = ws.Range(ws.Cells(2, 1), ws.Cells(lastRow, lastCol))
    
    ' Convert data to JSON
    tradesData = ConvertRangeToJSON(dataRange, ws)
    
    If tradesData = "" Then
        MsgBox "Failed to convert data to JSON format.", vbExclamation, "Conversion Error"
        Exit Sub
    End If
    
    ' Show progress
    Application.ScreenUpdating = False
    Application.Cursor = xlWait
    
    ' Upload data to API
    response = UploadToAPI(tradesData)
    
    ' Reset UI
    Application.ScreenUpdating = True
    Application.Cursor = xlDefault
    
    ' Process response
    If response <> "" Then
        ProcessUploadResponse(response)
    Else
        MsgBox "Upload failed. Please check your connection and try again.", vbCritical, "Upload Failed"
    End If
End Sub

' Validate that the worksheet has the required column structure
Private Function ValidateDataStructure(ws As Worksheet, lastRow As Long, lastCol As Long) As Boolean
    Dim headerRow As Range
    Dim requiredCols As Variant
    Dim i As Integer
    Dim colIndex As Integer
    Dim missingCols As String
    
    ValidateDataStructure = True
    missingCols = ""
    
    ' Get header row
    Set headerRow = ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol))
    
    ' Split required columns
    requiredCols = Split(REQUIRED_COLUMNS, ",")
    
    ' Check for each required column
    For i = 0 To UBound(requiredCols)
        colIndex = FindColumnIndex(headerRow, Trim(requiredCols(i)))
        If colIndex = 0 Then
            missingCols = missingCols & Trim(requiredCols(i)) & ", "
        End If
    Next i
    
    ' If missing columns, show error and highlight
    If missingCols <> "" Then
        missingCols = Left(missingCols, Len(missingCols) - 2) ' Remove trailing comma
        MsgBox "Missing required columns: " & missingCols & vbCrLf & vbCrLf & _
               "Please ensure your data has the following columns:" & vbCrLf & _
               "execution_ts, symbol, side, quantity, price, broker, trader", _
               vbExclamation, "Missing Required Columns"
        ValidateDataStructure = False
    End If
End Function

' Find the index of a column by name (case-insensitive)
Private Function FindColumnIndex(headerRow As Range, columnName As String) As Integer
    Dim cell As Range
    
    FindColumnIndex = 0
    
    For Each cell In headerRow.Cells
        If LCase(Trim(cell.Value)) = LCase(Trim(columnName)) Then
            FindColumnIndex = cell.Column
            Exit Function
        End If
    Next cell
End Function

' Convert a range of data to JSON format
Private Function ConvertRangeToJSON(dataRange As Range, ws As Worksheet) As String
    Dim jsonArray As String
    Dim row As Range
    Dim cell As Range
    Dim colIndex As Integer
    Dim tradeObject As String
    Dim firstRow As Boolean
    
    jsonArray = "["
    firstRow = True
    
    ' Get column indices for required fields
    Dim execTsCol As Integer, symbolCol As Integer, sideCol As Integer
    Dim qtyCol As Integer, priceCol As Integer, brokerCol As Integer, traderCol As Integer
    
    execTsCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "execution_ts")
    symbolCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "symbol")
    sideCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "side")
    qtyCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "quantity")
    priceCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "price")
    brokerCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "broker")
    traderCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, dataRange.Columns.Count)), "trader")
    
    ' Process each row
    For Each row In dataRange.Rows
        ' Skip empty rows
        If Application.WorksheetFunction.CountA(row) = 0 Then
            GoTo NextRow
        End If
        
        ' Build trade object
        tradeObject = "{"
        tradeObject = tradeObject & """execution_ts"": """ & EscapeJSON(CStr(row.Cells(1, execTsCol - dataRange.Column + 1).Value)) & ""","
        tradeObject = tradeObject & """symbol"": """ & EscapeJSON(CStr(row.Cells(1, symbolCol - dataRange.Column + 1).Value)) & ""","
        tradeObject = tradeObject & """side"": """ & EscapeJSON(CStr(row.Cells(1, sideCol - dataRange.Column + 1).Value)) & ""","
        tradeObject = tradeObject & """quantity"": " & CDbl(row.Cells(1, qtyCol - dataRange.Column + 1).Value) & ","
        tradeObject = tradeObject & """price"": " & CDbl(row.Cells(1, priceCol - dataRange.Column + 1).Value) & ","
        tradeObject = tradeObject & """broker"": """ & EscapeJSON(CStr(row.Cells(1, brokerCol - dataRange.Column + 1).Value)) & ""","
        tradeObject = tradeObject & """trader"": """ & EscapeJSON(CStr(row.Cells(1, traderCol - dataRange.Column + 1).Value)) & """"
        tradeObject = tradeObject & "}"
        
        ' Add to array
        If Not firstRow Then
            jsonArray = jsonArray & ","
        End If
        jsonArray = jsonArray & tradeObject
        firstRow = False
        
NextRow:
    Next row
    
    jsonArray = jsonArray & "]"
    
    ' Wrap in the expected API format
    ConvertRangeToJSON = "{""trades"": " & jsonArray & "}"
End Function

' Escape special characters for JSON
Private Function EscapeJSON(text As String) As String
    Dim result As String
    
    result = text
    result = Replace(result, "\", "\\")
    result = Replace(result, """", "\""")
    result = Replace(result, vbCrLf, "\n")
    result = Replace(result, vbCr, "\r")
    result = Replace(result, vbTab, "\t")
    
    EscapeJSON = result
End Function

' Upload JSON data to the API
Private Function UploadToAPI(jsonData As String) As String
    Dim http As Object
    Dim url As String
    Dim response As String
    
    On Error GoTo ErrorHandler
    
    ' Create HTTP object
    Set http = CreateObject("MSXML2.XMLHTTP")
    
    ' Build URL
    url = API_BASE_URL & API_ENDPOINT
    
    ' Configure request
    http.Open "POST", url, False
    http.setRequestHeader "Content-Type", "application/json"
    http.setRequestHeader "Accept", "application/json"
    
    ' Set timeout
    http.setTimeouts 0, 0, TIMEOUT_SECONDS * 1000, TIMEOUT_SECONDS * 1000
    
    ' Send request
    http.send jsonData
    
    ' Check response
    If http.Status = 200 Then
        response = http.responseText
    Else
        response = ""
        MsgBox "API Error: " & http.Status & " - " & http.statusText, vbCritical, "API Error"
    End If
    
    UploadToAPI = response
    Exit Function
    
ErrorHandler:
    MsgBox "Error uploading data: " & Err.Description, vbCritical, "Upload Error"
    UploadToAPI = ""
End Function

' Process the upload response and show results
Private Sub ProcessUploadResponse(response As String)
    Dim json As Object
    Dim totalTrades As Long
    Dim successfulTrades As Long
    Dim failedTrades As Long
    Dim errorRate As Double
    Dim runId As String
    Dim message As String
    
    On Error GoTo ErrorHandler
    
    ' Parse JSON response
    Set json = ParseJSON(response)
    
    If Not json Is Nothing Then
        totalTrades = json("total_trades")
        successfulTrades = json("successful_trades")
        failedTrades = json("failed_trades")
        errorRate = json("error_rate")
        runId = json("run_id")
        
        ' Build message
        message = "Upload completed!" & vbCrLf & vbCrLf
        message = message & "Total Trades: " & totalTrades & vbCrLf
        message = message & "Successful: " & successfulTrades & vbCrLf
        message = message & "Failed: " & failedTrades & vbCrLf
        message = message & "Error Rate: " & Format(errorRate, "0.00") & "%" & vbCrLf & vbCrLf
        message = message & "Run ID: " & runId & vbCrLf & vbCrLf
        message = message & "You can view detailed results in the dashboard."
        
        ' Show results
        MsgBox message, vbInformation, "Upload Results"
        
        ' Optionally open dashboard
        If MsgBox("Would you like to open the dashboard to view detailed results?", vbYesNo + vbQuestion, "Open Dashboard") = vbYes Then
            OpenDashboard
        End If
    Else
        MsgBox "Failed to parse response from server.", vbExclamation, "Response Error"
    End If
    
    Exit Sub
    
ErrorHandler:
    MsgBox "Error processing response: " & Err.Description, vbExclamation, "Response Error"
End Sub

' Simple JSON parser (basic implementation)
Private Function ParseJSON(jsonString As String) As Object
    ' This is a simplified JSON parser for basic response parsing
    ' In a production environment, you might want to use a more robust JSON library
    
    Dim result As Object
    Dim startPos As Long, endPos As Long
    Dim key As String, value As String
    
    On Error GoTo ErrorHandler
    
    ' Create a dictionary to hold the parsed data
    Set result = CreateObject("Scripting.Dictionary")
    
    ' Extract basic fields (this is a simplified parser)
    ' In practice, you'd want a more robust JSON parser
    
    ' Extract total_trades
    startPos = InStr(jsonString, """total_trades"":")
    If startPos > 0 Then
        startPos = startPos + Len("""total_trades"":")
        endPos = InStr(startPos, jsonString, ",")
        If endPos = 0 Then endPos = InStr(startPos, jsonString, "}")
        value = Mid(jsonString, startPos, endPos - startPos)
        result("total_trades") = CLng(Trim(value))
    End If
    
    ' Extract successful_trades
    startPos = InStr(jsonString, """successful_trades"":")
    If startPos > 0 Then
        startPos = startPos + Len("""successful_trades"":")
        endPos = InStr(startPos, jsonString, ",")
        If endPos = 0 Then endPos = InStr(startPos, jsonString, "}")
        value = Mid(jsonString, startPos, endPos - startPos)
        result("successful_trades") = CLng(Trim(value))
    End If
    
    ' Extract failed_trades
    startPos = InStr(jsonString, """failed_trades"":")
    If startPos > 0 Then
        startPos = startPos + Len("""failed_trades"":")
        endPos = InStr(startPos, jsonString, ",")
        If endPos = 0 Then endPos = InStr(startPos, jsonString, "}")
        value = Mid(jsonString, startPos, endPos - startPos)
        result("failed_trades") = CLng(Trim(value))
    End If
    
    ' Extract error_rate
    startPos = InStr(jsonString, """error_rate"":")
    If startPos > 0 Then
        startPos = startPos + Len("""error_rate"":")
        endPos = InStr(startPos, jsonString, ",")
        If endPos = 0 Then endPos = InStr(startPos, jsonString, "}")
        value = Mid(jsonString, startPos, endPos - startPos)
        result("error_rate") = CDbl(Trim(value))
    End If
    
    ' Extract run_id
    startPos = InStr(jsonString, """run_id"":""")
    If startPos > 0 Then
        startPos = startPos + Len("""run_id"":""")
        endPos = InStr(startPos, jsonString, """")
        If endPos > 0 Then
            value = Mid(jsonString, startPos, endPos - startPos)
            result("run_id") = value
        End If
    End If
    
    Set ParseJSON = result
    Exit Function
    
ErrorHandler:
    Set ParseJSON = Nothing
End Function

' Open the dashboard in the default browser
Private Sub OpenDashboard()
    Dim dashboardUrl As String
    
    ' Construct dashboard URL (assuming Streamlit runs on port 8501)
    dashboardUrl = "http://localhost:8501"
    
    ' Open in default browser
    Shell "cmd /c start " & dashboardUrl, vbHide
End Sub

' Validate individual cells and highlight errors
Public Sub ValidateAndHighlightErrors()
    Dim ws As Worksheet
    Dim lastRow As Long
    Dim lastCol As Long
    Dim row As Long
    Dim col As Integer
    Dim cell As Range
    Dim hasErrors As Boolean
    
    ' Get the active worksheet
    Set ws = ActiveSheet
    
    ' Find the last row and column with data
    lastRow = ws.Cells(ws.Rows.Count, 1).End(xlUp).Row
    lastCol = ws.Cells(1, ws.Columns.Count).End(xlToLeft).Column
    
    ' Clear previous highlighting
    ws.Cells.ClearFormats
    
    ' Check if we have data
    If lastRow < 2 Then
        MsgBox "No data found in the worksheet.", vbExclamation, "No Data"
        Exit Sub
    End If
    
    ' Validate data structure first
    If Not ValidateDataStructure(ws, lastRow, lastCol) Then
        Exit Sub
    End If
    
    hasErrors = False
    
    ' Get column indices
    Dim execTsCol As Integer, symbolCol As Integer, sideCol As Integer
    Dim qtyCol As Integer, priceCol As Integer, brokerCol As Integer, traderCol As Integer
    
    execTsCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "execution_ts")
    symbolCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "symbol")
    sideCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "side")
    qtyCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "quantity")
    priceCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "price")
    brokerCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "broker")
    traderCol = FindColumnIndex(ws.Range(ws.Cells(1, 1), ws.Cells(1, lastCol)), "trader")
    
    ' Validate each row
    For row = 2 To lastRow
        ' Check execution_ts
        Set cell = ws.Cells(row, execTsCol)
        If Not IsDate(cell.Value) And cell.Value <> "" Then
            cell.Interior.Color = RGB(255, 200, 200) ' Light red
            hasErrors = True
        End If
        
        ' Check symbol
        Set cell = ws.Cells(row, symbolCol)
        If cell.Value = "" Or IsNull(cell.Value) Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
        
        ' Check side
        Set cell = ws.Cells(row, sideCol)
        If UCase(Trim(cell.Value)) <> "BUY" And UCase(Trim(cell.Value)) <> "SELL" Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
        
        ' Check quantity
        Set cell = ws.Cells(row, qtyCol)
        If Not IsNumeric(cell.Value) Or cell.Value <= 0 Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
        
        ' Check price
        Set cell = ws.Cells(row, priceCol)
        If Not IsNumeric(cell.Value) Or cell.Value <= 0 Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
        
        ' Check broker
        Set cell = ws.Cells(row, brokerCol)
        If cell.Value = "" Or IsNull(cell.Value) Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
        
        ' Check trader
        Set cell = ws.Cells(row, traderCol)
        If cell.Value = "" Or IsNull(cell.Value) Then
            cell.Interior.Color = RGB(255, 200, 200)
            hasErrors = True
        End If
    Next row
    
    ' Show results
    If hasErrors Then
        MsgBox "Validation complete. Cells with errors are highlighted in red." & vbCrLf & vbCrLf & _
               "Please fix the highlighted cells before uploading.", vbInformation, "Validation Results"
    Else
        MsgBox "Validation complete. No errors found. Data is ready for upload!", vbInformation, "Validation Results"
    End If
End Sub

' Clear all formatting from the worksheet
Public Sub ClearFormatting()
    ActiveSheet.Cells.ClearFormats
    MsgBox "All formatting has been cleared.", vbInformation, "Formatting Cleared"
End Sub

