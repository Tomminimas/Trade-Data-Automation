# Excel VBA Add-in for Trade Data Upload

This directory contains the Excel VBA add-in that allows analysts to upload trade data directly from their spreadsheets to the Trade Data Automation API.

## Files

- `module_upload.bas` - VBA module containing all the upload functionality
- `TradeUploader.xlsm` - Sample Excel workbook with the VBA code pre-installed

## Features

### Data Validation
- Validates required columns: `execution_ts`, `symbol`, `side`, `quantity`, `price`, `broker`, `trader`
- Highlights cells with validation errors in red
- Checks data types and business rules (e.g., side must be BUY/SELL, quantities must be positive)

### Upload Functionality
- Converts Excel data to JSON format
- Sends data to the FastAPI backend via HTTP POST
- Handles API responses and error messages
- Shows upload results with success/failure counts

### User Interface
- Simple button-based interface
- Progress indicators during upload
- Detailed error reporting
- Option to open dashboard after upload

## Installation

### Method 1: Use the Pre-configured Workbook
1. Open `TradeUploader.xlsm`
2. Enable macros when prompted
3. The workbook is ready to use

### Method 2: Add to Existing Workbook
1. Open your Excel workbook
2. Press `Alt + F11` to open the VBA editor
3. Right-click on your workbook in the Project Explorer
4. Select `Insert > Module`
5. Copy the contents of `module_upload.bas` into the new module
6. Save the workbook as `.xlsm` format

## Usage

### 1. Prepare Your Data
Ensure your data has the following columns in the first row:
- `execution_ts` - Trade execution timestamp (e.g., "2024-01-15 10:30:00")
- `symbol` - Trading symbol (e.g., "AAPL")
- `side` - Trade side ("BUY" or "SELL")
- `quantity` - Number of shares/units
- `price` - Price per share/unit
- `broker` - Broker identifier
- `trader` - Trader name

### 2. Validate Data
1. Click the "Validate Data" button (if available) or run `ValidateAndHighlightErrors` macro
2. Review any highlighted cells with errors
3. Fix the errors before proceeding

### 3. Upload Data
1. Click the "Upload Trades" button or run the `UploadTrades` macro
2. Wait for the upload to complete
3. Review the results dialog
4. Optionally open the dashboard to view detailed results

## API Configuration

The add-in is configured to connect to:
- **API Base URL**: `http://localhost:8000/api/v1`
- **Endpoint**: `/trades/bulk`
- **Timeout**: 30 seconds

To change the API URL:
1. Open the VBA editor (`Alt + F11`)
2. Find the `API_BASE_URL` constant in the module
3. Update the URL to point to your API server
4. Save the workbook

## Error Handling

The add-in includes comprehensive error handling:

### Validation Errors
- Missing required columns
- Invalid data types
- Business rule violations
- Empty or null values

### API Errors
- Connection timeouts
- HTTP error responses
- JSON parsing errors
- Server unavailable

### User Feedback
- Clear error messages
- Visual highlighting of problematic cells
- Detailed upload results
- Option to retry failed uploads

## Security Considerations

- The add-in sends data over HTTP (not HTTPS) by default
- No authentication is implemented (suitable for internal networks)
- For production use, consider:
  - Using HTTPS
  - Implementing API authentication
  - Adding data encryption
  - Network security measures

## Troubleshooting

### Common Issues

1. **"No data found" error**
   - Ensure your data starts from row 2 (row 1 should be headers)
   - Check that there are no empty rows at the top

2. **"Missing required columns" error**
   - Verify column names match exactly (case-insensitive)
   - Check for extra spaces in column headers

3. **"API Error" messages**
   - Verify the API server is running
   - Check the API URL configuration
   - Ensure network connectivity

4. **Upload fails silently**
   - Check Windows Firewall settings
   - Verify the API endpoint is accessible
   - Check the VBA error handling

### Debug Mode

To enable debug mode:
1. Open VBA editor
2. Add `Debug.Print` statements to trace execution
3. Use `F8` to step through code line by line
4. Check the Immediate window for debug output

## Customization

### Adding New Validation Rules
1. Modify the `ValidateAndHighlightErrors` function
2. Add new validation logic in the row processing loop
3. Update error highlighting as needed

### Modifying API Endpoint
1. Change the `API_ENDPOINT` constant
2. Update the JSON structure in `ConvertRangeToJSON`
3. Modify response parsing in `ProcessUploadResponse`

### Adding New Features
- Batch processing for large datasets
- Progress bars for long uploads
- Data transformation before upload
- Integration with other Excel features

## Support

For issues or questions:
1. Check the error messages carefully
2. Verify your data format matches requirements
3. Test with a small dataset first
4. Check the API server logs
5. Review the VBA code for customization needs

## Version History

- **v1.0.0** - Initial release with basic upload functionality
- Basic validation and error handling
- JSON conversion and API communication
- User-friendly interface and feedback

