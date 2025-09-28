"""Streamlit dashboard for Trade Data Automation System."""

import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
from plotly.subplots import make_subplots

# Page configuration
st.set_page_config(
    page_title="Trade Data Automation Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
API_BASE_URL = "http://localhost:8000/api/v1"


class AuthManager:
    """Handle authentication in Streamlit."""
    
    @staticmethod
    def login(username: str, password: str) -> Optional[Dict]:
        """Login user and store tokens in session state."""
        try:
            response = requests.post(
                f"{API_BASE_URL}/auth/login",
                json={"username": username, "password": password}
            )
            if response.status_code == 200:
                tokens = response.json()
                st.session_state.access_token = tokens["access_token"]
                st.session_state.refresh_token = tokens["refresh_token"]
                st.session_state.authenticated = True
                
                # Get user profile
                user_profile = AuthManager.get_user_profile()
                if user_profile:
                    st.session_state.user = user_profile
                
                return tokens
            else:
                return None
        except requests.exceptions.RequestException:
            return None
    
    @staticmethod
    def logout():
        """Logout user and clear session state."""
        if "access_token" in st.session_state:
            try:
                requests.post(
                    f"{API_BASE_URL}/auth/logout",
                    headers=AuthManager.get_auth_headers()
                )
            except:
                pass  # Ignore logout errors
        
        # Clear session state
        for key in ["access_token", "refresh_token", "authenticated", "user"]:
            if key in st.session_state:
                del st.session_state[key]
    
    @staticmethod
    def get_auth_headers() -> Dict[str, str]:
        """Get authentication headers."""
        if "access_token" in st.session_state:
            return {"Authorization": f"Bearer {st.session_state.access_token}"}
        return {}
    
    @staticmethod
    def is_authenticated() -> bool:
        """Check if user is authenticated."""
        return st.session_state.get("authenticated", False)
    
    @staticmethod
    def get_user_profile() -> Optional[Dict]:
        """Get current user profile."""
        try:
            response = requests.get(
                f"{API_BASE_URL}/auth/me",
                headers=AuthManager.get_auth_headers()
            )
            if response.status_code == 200:
                return response.json()
        except:
            pass
        return None
    
    @staticmethod
    def is_admin() -> bool:
        """Check if current user is admin."""
        user = st.session_state.get("user")
        return user and user.get("role") == "Admin"
    
    @staticmethod
    def refresh_token():
        """Refresh access token."""
        if "refresh_token" in st.session_state:
            try:
                response = requests.post(
                    f"{API_BASE_URL}/auth/refresh",
                    json={"refresh_token": st.session_state.refresh_token}
                )
                if response.status_code == 200:
                    tokens = response.json()
                    st.session_state.access_token = tokens["access_token"]
                    st.session_state.refresh_token = tokens["refresh_token"]
                    return True
            except:
                pass
        return False


def get_api_data(endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
    """Get data from API endpoint with authentication."""
    try:
        headers = AuthManager.get_auth_headers()
        response = requests.get(f"{API_BASE_URL}{endpoint}", params=params, headers=headers)
        
        if response.status_code == 401:
            # Try to refresh token
            if AuthManager.refresh_token():
                headers = AuthManager.get_auth_headers()
                response = requests.get(f"{API_BASE_URL}{endpoint}", params=params, headers=headers)
            else:
                st.error("Authentication expired. Please login again.")
                AuthManager.logout()
                st.rerun()
                return None
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error fetching data from API: {e}")
        return None


def post_api_data(endpoint: str, data: Dict) -> Optional[Dict]:
    """Post data to API endpoint with authentication."""
    try:
        headers = AuthManager.get_auth_headers()
        response = requests.post(f"{API_BASE_URL}{endpoint}", json=data, headers=headers)
        
        if response.status_code == 401:
            # Try to refresh token
            if AuthManager.refresh_token():
                headers = AuthManager.get_auth_headers()
                response = requests.post(f"{API_BASE_URL}{endpoint}", json=data, headers=headers)
            else:
                st.error("Authentication expired. Please login again.")
                AuthManager.logout()
                st.rerun()
                return None
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Error posting data to API: {e}")
        return None


def show_login_page():
    """Show login page."""
    st.title("🔐 Trade Data Automation Login")
    st.markdown("---")
    
    # Center the login form
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        st.subheader("Please Login")
        
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit_button = st.form_submit_button("Login")
            
            if submit_button:
                if username and password:
                    with st.spinner("Logging in..."):
                        tokens = AuthManager.login(username, password)
                        if tokens:
                            st.success("✅ Login successful!")
                            st.rerun()
                        else:
                            st.error("❌ Invalid username or password")
                else:
                    st.error("Please enter both username and password")
        
        # Demo credentials info
        st.info("""
        **Demo Credentials:**
        - Admin: `admin` / `AdminPass123!`
        - Analyst: `analyst` / `AdminPass123!`
        """)


def show_user_info_sidebar():
    """Show user information in sidebar."""
    if AuthManager.is_authenticated():
        user = st.session_state.get("user", {})
        
        st.sidebar.markdown("---")
        st.sidebar.subheader("👤 User Info")
        st.sidebar.write(f"**Username:** {user.get('username', 'Unknown')}")
        st.sidebar.write(f"**Role:** {user.get('role', 'Unknown')}")
        st.sidebar.write(f"**Email:** {user.get('email', 'Unknown')}")
        
        if st.sidebar.button("🚪 Logout"):
            AuthManager.logout()
            st.rerun()


def main():
    """Main dashboard application."""
    
    # Check authentication
    if not AuthManager.is_authenticated():
        show_login_page()
        return
    
    # Header
    st.title("📊 Trade Data Automation Dashboard")
    st.markdown("---")
    
    # Sidebar navigation
    st.sidebar.title("Navigation")
    
    # Build navigation options based on user role
    nav_options = [
        "Overview", "Ingestion Runs", "Error Analysis", 
        "KPIs", "Data Upload", "System Health"
    ]
    
    # Add admin-only pages
    if AuthManager.is_admin():
        nav_options.extend(["Admin Panel", "User Management", "Error Overrides"])
    
    page = st.sidebar.selectbox("Select Page", nav_options)
    
    # Show user info in sidebar
    show_user_info_sidebar()
    
    # API Health Check
    health_data = get_api_data("/health")
    if health_data:
        if health_data["status"] == "healthy":
            st.sidebar.success("🟢 API Connected")
        else:
            st.sidebar.error("🔴 API Issues")
    else:
        st.sidebar.error("🔴 API Unavailable")
    
    # Route to appropriate page
    if page == "Overview":
        show_overview_page()
    elif page == "Ingestion Runs":
        show_ingestion_runs_page()
    elif page == "Error Analysis":
        show_error_analysis_page()
    elif page == "KPIs":
        show_kpis_page()
    elif page == "Data Upload":
        show_data_upload_page()
    elif page == "System Health":
        show_system_health_page()
    elif page == "Admin Panel":
        show_admin_panel_page()
    elif page == "User Management":
        show_user_management_page()
    elif page == "Error Overrides":
        show_error_overrides_page()


def show_overview_page():
    """Show overview dashboard page."""
    st.header("📈 System Overview")
    
    # Get summary statistics
    stats = get_api_data("/trades/stats/summary")
    run_stats = get_api_data("/runs/stats/summary", {"days": 7})
    
    if stats and run_stats:
        # Key metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                label="Total Trades",
                value=f"{stats['total_trades']:,}",
                delta=None
            )
        
        with col2:
            st.metric(
                label="Unique Symbols",
                value=f"{stats['unique_symbols']:,}",
                delta=None
            )
        
        with col3:
            st.metric(
                label="Success Rate (7d)",
                value=f"{run_stats['success_rate']:.1f}%",
                delta=None
            )
        
        with col4:
            st.metric(
                label="Avg Throughput",
                value=f"{run_stats['avg_throughput_rows_per_minute']:.0f} rows/min",
                delta=None
            )
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Trade volume by side
            fig = go.Figure(data=[
                go.Bar(name='Buy', x=['Buy'], y=[stats['buy_trades']]),
                go.Bar(name='Sell', x=['Sell'], y=[stats['sell_trades']])
            ])
            fig.update_layout(title="Trades by Side", barmode='group')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Recent ingestion runs
            runs_data = get_api_data("/runs", {"limit": 10})
            if runs_data:
                df_runs = pd.DataFrame(runs_data)
                fig = px.bar(
                    df_runs,
                    x='started_at',
                    y='rows_loaded',
                    title="Recent Ingestion Runs",
                    labels={'started_at': 'Date', 'rows_loaded': 'Rows Loaded'}
                )
                st.plotly_chart(fig, use_container_width=True)
    
    else:
        st.error("Unable to load overview data")


def show_ingestion_runs_page():
    """Show ingestion runs page."""
    st.header("🔄 Ingestion Runs")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "running", "completed", "failed", "cancelled"]
        )
    
    with col2:
        limit = st.number_input("Number of runs to show", min_value=10, max_value=1000, value=100)
    
    with col3:
        if st.button("Refresh Data"):
            st.rerun()
    
    # Get runs data
    params = {"limit": limit}
    if status_filter != "All":
        params["status"] = status_filter
    
    runs_data = get_api_data("/runs", params)
    
    if runs_data:
        df_runs = pd.DataFrame(runs_data)
        
        # Convert datetime columns
        df_runs['started_at'] = pd.to_datetime(df_runs['started_at'])
        df_runs['ended_at'] = pd.to_datetime(df_runs['ended_at'])
        
        # Display runs table
        st.subheader("Recent Ingestion Runs")
        
        # Select columns to display
        display_columns = [
            'run_id', 'status', 'started_at', 'ended_at', 
            'rows_total', 'rows_loaded', 'rows_failed', 'error_rate'
        ]
        
        st.dataframe(
            df_runs[display_columns],
            use_container_width=True,
            hide_index=True
        )
        
        # Run details
        st.subheader("Run Details")
        selected_run_id = st.selectbox(
            "Select a run to view details",
            df_runs['run_id'].tolist()
        )
        
        if selected_run_id:
            run_details = get_api_data(f"/runs/{selected_run_id}")
            if run_details:
                col1, col2 = st.columns(2)
                
                with col1:
                    st.json(run_details)
                
                with col2:
                    # Show errors for this run
                    errors = get_api_data(f"/runs/{selected_run_id}/errors")
                    if errors:
                        st.subheader("Errors")
                        df_errors = pd.DataFrame(errors)
                        st.dataframe(df_errors, use_container_width=True)
    
    else:
        st.error("Unable to load ingestion runs data")


def show_error_analysis_page():
    """Show error analysis page."""
    st.header("🚨 Error Analysis")
    
    # Time period filter
    days = st.slider("Analysis Period (days)", min_value=1, max_value=90, value=30)
    
    # Get error analysis data
    error_analysis = get_api_data("/runs/errors/analysis", {"days": days})
    
    if error_analysis:
        col1, col2 = st.columns(2)
        
        with col1:
            # Error types
            st.subheader("Errors by Type")
            error_types_df = pd.DataFrame(error_analysis["error_types"])
            
            if not error_types_df.empty:
                fig = px.pie(
                    error_types_df,
                    values='count',
                    names='error_type',
                    title=f"Error Distribution ({days} days)"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No errors found in the selected period")
        
        with col2:
            # Top error columns
            st.subheader("Top Error Columns")
            column_errors_df = pd.DataFrame(error_analysis["top_error_columns"])
            
            if not column_errors_df.empty:
                fig = px.bar(
                    column_errors_df,
                    x='column',
                    y='count',
                    title=f"Errors by Column ({days} days)"
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No column errors found")
        
        # Daily error trends
        st.subheader("Daily Error Trends")
        daily_errors_df = pd.DataFrame(error_analysis["daily_error_trends"])
        
        if not daily_errors_df.empty:
            daily_errors_df['date'] = pd.to_datetime(daily_errors_df['date'])
            
            fig = px.line(
                daily_errors_df,
                x='date',
                y='error_count',
                title=f"Daily Error Count ({days} days)"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No daily error data available")
    
    else:
        st.error("Unable to load error analysis data")


def show_kpis_page():
    """Show KPIs page."""
    st.header("📊 Key Performance Indicators")
    
    # Date range filter
    col1, col2 = st.columns(2)
    
    with col1:
        start_date = st.date_input(
            "Start Date",
            value=datetime.now() - timedelta(days=30)
        )
    
    with col2:
        end_date = st.date_input(
            "End Date",
            value=datetime.now()
        )
    
    # Get KPIs data
    kpis_data = get_api_data("/kpis/daily", {
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat()
    })
    
    if kpis_data:
        df_kpis = pd.DataFrame(kpis_data)
        df_kpis['date'] = pd.to_datetime(df_kpis['date'])
        
        # Summary metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            avg_error_rate = df_kpis['avg_error_rate'].mean()
            st.metric("Avg Error Rate", f"{avg_error_rate:.2f}%")
        
        with col2:
            avg_throughput = df_kpis['avg_throughput'].mean()
            st.metric("Avg Throughput", f"{avg_throughput:.0f} rows/min")
        
        with col3:
            total_trades = df_kpis['total_trades'].sum()
            st.metric("Total Trades", f"{total_trades:,}")
        
        with col4:
            total_volume = df_kpis['total_volume'].sum()
            st.metric("Total Volume", f"${total_volume:,.2f}")
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Error rate trend
            fig = px.line(
                df_kpis,
                x='date',
                y='avg_error_rate',
                title="Daily Error Rate Trend"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Throughput trend
            fig = px.line(
                df_kpis,
                x='date',
                y='avg_throughput',
                title="Daily Throughput Trend"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Trade volume and count
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=('Daily Trade Count', 'Daily Trade Volume'),
            vertical_spacing=0.1
        )
        
        fig.add_trace(
            go.Scatter(x=df_kpis['date'], y=df_kpis['total_trades'], name='Trade Count'),
            row=1, col=1
        )
        
        fig.add_trace(
            go.Scatter(x=df_kpis['date'], y=df_kpis['total_volume'], name='Trade Volume'),
            row=2, col=1
        )
        
        fig.update_layout(height=600, title_text="Trade Activity Overview")
        st.plotly_chart(fig, use_container_width=True)
        
        # Detailed KPIs table
        st.subheader("Detailed KPIs")
        st.dataframe(df_kpis, use_container_width=True)
    
    else:
        st.error("Unable to load KPIs data")


def show_data_upload_page():
    """Show data upload page."""
    st.header("📤 Data Upload")
    
    # File upload
    uploaded_file = st.file_uploader(
        "Choose a CSV or Excel file",
        type=['csv', 'xlsx', 'xls'],
        help="Upload trade data in CSV or Excel format"
    )
    
    if uploaded_file is not None:
        # Display file info
        st.subheader("File Information")
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("File Name", uploaded_file.name)
        
        with col2:
            st.metric("File Size", f"{uploaded_file.size / 1024:.1f} KB")
        
        with col3:
            st.metric("File Type", uploaded_file.name.split('.')[-1].upper())
        
        # Preview data
        st.subheader("Data Preview")
        
        try:
            if uploaded_file.name.endswith('.csv'):
                df = pd.read_csv(uploaded_file)
            else:
                df = pd.read_excel(uploaded_file)
            
            st.dataframe(df.head(10), use_container_width=True)
            
            # Data validation
            st.subheader("Data Validation")
            
            # Check required columns
            required_columns = [
                'execution_ts', 'symbol', 'side', 'quantity', 
                'price', 'broker', 'trader'
            ]
            
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                st.error(f"Missing required columns: {missing_columns}")
            else:
                st.success("✅ All required columns present")
            
            # Upload button
            if st.button("Upload Data", disabled=bool(missing_columns)):
                with st.spinner("Uploading data..."):
                    # Convert DataFrame to list of dictionaries
                    trades_data = df.to_dict('records')
                    
                    # Prepare data for API
                    upload_data = {"trades": trades_data}
                    
                    # Upload to API
                    result = post_api_data("/trades/bulk", upload_data)
                    
                    if result:
                        st.success("✅ Data uploaded successfully!")
                        
                        # Display results
                        col1, col2, col3, col4 = st.columns(4)
                        
                        with col1:
                            st.metric("Total Trades", result['total_trades'])
                        
                        with col2:
                            st.metric("Successful", result['successful_trades'])
                        
                        with col3:
                            st.metric("Failed", result['failed_trades'])
                        
                        with col4:
                            st.metric("Error Rate", f"{result['error_rate']:.2f}%")
                        
                        # Show errors if any
                        if result['errors']:
                            st.subheader("Errors")
                            errors_df = pd.DataFrame(result['errors'])
                            st.dataframe(errors_df, use_container_width=True)
                    
                    else:
                        st.error("❌ Upload failed")
        
        except Exception as e:
            st.error(f"Error reading file: {e}")


def show_system_health_page():
    """Show system health page."""
    st.header("🏥 System Health")
    
    # Health check
    health_data = get_api_data("/health")
    
    if health_data:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            status_color = "🟢" if health_data["status"] == "healthy" else "🔴"
            st.metric("API Status", f"{status_color} {health_data['status'].title()}")
        
        with col2:
            st.metric("Database", health_data["database_status"])
        
        with col3:
            uptime_hours = health_data["uptime_seconds"] / 3600
            st.metric("Uptime", f"{uptime_hours:.1f} hours")
        
        with col4:
            st.metric("Version", health_data["version"])
        
        # System metrics
        st.subheader("System Metrics")
        metrics_data = get_api_data("/metrics")
        
        if metrics_data:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Database Metrics (7 days)")
                db_metrics = metrics_data["database_metrics"]
                
                for key, value in db_metrics.items():
                    st.metric(key.replace("_", " ").title(), f"{value:,}")
            
            with col2:
                st.subheader("Ingestion Metrics (7 days)")
                ingestion_metrics = metrics_data["ingestion_metrics"]
                
                for key, value in ingestion_metrics.items():
                    if isinstance(value, float):
                        st.metric(key.replace("_", " ").title(), f"{value:.2f}")
                    else:
                        st.metric(key.replace("_", " ").title(), f"{value:,}")
        
        # Health details
        st.subheader("Health Details")
        st.json(health_data)
    
    else:
        st.error("Unable to retrieve system health information")


def show_admin_panel_page():
    """Show admin panel page."""
    if not AuthManager.is_admin():
        st.error("❌ Access denied. Admin privileges required.")
        return
    
    st.header("🔧 Admin Panel")
    
    # System statistics
    st.subheader("System Statistics")
    
    admin_health = get_api_data("/admin/system/health")
    if admin_health:
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Users", admin_health["database_statistics"]["users_count"])
        
        with col2:
            st.metric("Total Trades", admin_health["database_statistics"]["trades_count"])
        
        with col3:
            st.metric("Database Size", admin_health["database_statistics"]["database_size"])
        
        with col4:
            st.metric("Recent Logins (24h)", admin_health["recent_activity_24h"]["recent_logins"])
    
    # Override statistics
    st.subheader("Error Override Statistics")
    
    override_stats = get_api_data("/admin/overrides/stats")
    if override_stats:
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Overrides by Status")
            if override_stats["status_breakdown"]:
                status_df = pd.DataFrame([
                    {"Status": k, "Count": v} 
                    for k, v in override_stats["status_breakdown"].items()
                ])
                fig = px.pie(status_df, values="Count", names="Status")
                st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.subheader("Top Override Users")
            if override_stats["top_users"]:
                users_df = pd.DataFrame(override_stats["top_users"])
                fig = px.bar(users_df, x="username", y="count")
                st.plotly_chart(fig, use_container_width=True)
    
    # System maintenance
    st.subheader("System Maintenance")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Cleanup Old Overrides")
        days_old = st.number_input("Days old", min_value=30, max_value=365, value=90)
        
        if st.button("Cleanup Old Overrides"):
            with st.spinner("Cleaning up..."):
                result = post_api_data("/admin/system/cleanup-overrides", {"days_old": days_old})
                if result:
                    st.success(f"✅ {result['message']}")
                else:
                    st.error("❌ Cleanup failed")
    
    with col2:
        st.subheader("Recent System Activity")
        if admin_health:
            activity = admin_health["recent_activity_24h"]
            st.metric("Recent Overrides", activity["recent_overrides"])
            st.metric("Recent Trades", activity["recent_trades"])


def show_user_management_page():
    """Show user management page."""
    if not AuthManager.is_admin():
        st.error("❌ Access denied. Admin privileges required.")
        return
    
    st.header("👥 User Management")
    
    # User list
    st.subheader("Users")
    
    users_data = get_api_data("/auth/users")
    if users_data:
        df_users = pd.DataFrame(users_data)
        
        # Display users table
        st.dataframe(df_users[[
            'user_id', 'username', 'email', 'role', 
            'is_active', 'created_at', 'last_login'
        ]], use_container_width=True)
        
        # User actions
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Create New User")
            
            with st.form("create_user_form"):
                new_username = st.text_input("Username")
                new_email = st.text_input("Email")
                new_password = st.text_input("Password", type="password")
                new_role = st.selectbox("Role", ["Analyst", "Admin"])
                new_full_name = st.text_input("Full Name (optional)")
                
                if st.form_submit_button("Create User"):
                    if new_username and new_email and new_password:
                        user_data = {
                            "username": new_username,
                            "email": new_email,
                            "password": new_password,
                            "role": new_role,
                            "full_name": new_full_name or None
                        }
                        
                        result = post_api_data("/auth/register", user_data)
                        if result:
                            st.success("✅ User created successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to create user")
                    else:
                        st.error("Please fill in all required fields")
        
        with col2:
            st.subheader("Update User")
            
            selected_user_id = st.selectbox(
                "Select User to Update",
                df_users['user_id'].tolist(),
                format_func=lambda x: f"{df_users[df_users['user_id']==x]['username'].iloc[0]} ({x})"
            )
            
            if selected_user_id:
                selected_user = df_users[df_users['user_id'] == selected_user_id].iloc[0]
                
                with st.form("update_user_form"):
                    update_email = st.text_input("Email", value=selected_user['email'])
                    update_role = st.selectbox("Role", ["Analyst", "Admin"], 
                                             index=0 if selected_user['role'] == "Analyst" else 1)
                    update_active = st.checkbox("Active", value=selected_user['is_active'])
                    update_full_name = st.text_input("Full Name", value=selected_user.get('full_name', '') or '')
                    
                    if st.form_submit_button("Update User"):
                        update_data = {
                            "email": update_email,
                            "role": update_role,
                            "is_active": update_active,
                            "full_name": update_full_name or None
                        }
                        
                        result = post_api_data(f"/auth/users/{selected_user_id}", update_data)
                        if result:
                            st.success("✅ User updated successfully!")
                            st.rerun()
                        else:
                            st.error("❌ Failed to update user")
    
    # Audit logs
    st.subheader("Recent User Activity")
    
    audit_logs = get_api_data("/auth/audit-logs", {"limit": 20})
    if audit_logs:
        df_logs = pd.DataFrame(audit_logs)
        st.dataframe(df_logs[[
            'timestamp', 'action', 'resource_type', 
            'user_id', 'ip_address'
        ]], use_container_width=True)


def show_error_overrides_page():
    """Show error overrides page."""
    if not AuthManager.is_admin():
        st.error("❌ Access denied. Admin privileges required.")
        return
    
    st.header("⚠️ Error Overrides")
    
    # Filters
    col1, col2, col3 = st.columns(3)
    
    with col1:
        status_filter = st.selectbox(
            "Filter by Status",
            ["All", "applied", "reverted", "applied_with_errors"]
        )
    
    with col2:
        limit = st.number_input("Number of overrides", min_value=10, max_value=500, value=50)
    
    with col3:
        if st.button("Refresh"):
            st.rerun()
    
    # Get overrides data
    params = {"limit": limit}
    if status_filter != "All":
        params["status_filter"] = status_filter
    
    overrides_data = get_api_data("/admin/overrides", params)
    
    if overrides_data:
        df_overrides = pd.DataFrame(overrides_data)
        
        # Display overrides table
        st.subheader("Error Overrides")
        st.dataframe(df_overrides[[
            'override_id', 'error_id', 'status', 'override_reason',
            'created_at', 'applied_at', 'user_id'
        ]], use_container_width=True)
        
        # Override details
        st.subheader("Override Actions")
        
        selected_override_id = st.selectbox(
            "Select Override for Actions",
            df_overrides['override_id'].tolist()
        )
        
        if selected_override_id:
            selected_override = df_overrides[
                df_overrides['override_id'] == selected_override_id
            ].iloc[0]
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Override Details")
                st.json({
                    "Override ID": str(selected_override['override_id']),
                    "Error ID": str(selected_override['error_id']),
                    "Status": selected_override['status'],
                    "Reason": selected_override['override_reason'],
                    "Created At": str(selected_override['created_at']),
                    "Applied At": str(selected_override['applied_at']),
                    "User ID": selected_override['user_id']
                })
            
            with col2:
                st.subheader("Actions")
                
                if selected_override['status'] == 'applied':
                    if st.button("Revert Override", type="secondary"):
                        with st.spinner("Reverting override..."):
                            result = post_api_data(
                                f"/admin/overrides/{selected_override_id}/revert", 
                                {}
                            )
                            if result:
                                st.success("✅ Override reverted successfully!")
                                st.rerun()
                            else:
                                st.error("❌ Failed to revert override")
                else:
                    st.info(f"Override status: {selected_override['status']}")
                
                # Show corrected data if available
                if selected_override.get('corrected_data'):
                    st.subheader("Corrected Data")
                    st.json(selected_override['corrected_data'])
    
    else:
        st.error("Unable to load error overrides data")


if __name__ == "__main__":
    main()
