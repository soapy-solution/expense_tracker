# Expense Tracker - ML Enhanced

An AI-powered expense management application built with Python, Pygame, and MySQL that provides intelligent insights into your spending patterns through machine learning-based anomaly detection and predictive analytics.

## Features

### Core Functionality
- **Transaction Management**: Add, update, and delete expense transactions
- **Category-based Filtering**: Filter transactions by category for detailed analysis
- **Interactive Dashboard**: Real-time visualization of your financial data

### AI/ML Capabilities
- **Anomaly Detection**: Automatically identifies unusual spending patterns using statistical analysis (Z-score detection)
- **Monthly Predictions**: Predicts future monthly expenses per category using linear regression
- **Trend Analysis**: Tracks spending trends (increasing/decreasing) with confidence metrics

### Visualizations
- **Transaction History**: Scrollable list of all transactions with complete details
- **Category Breakdown**: Pie chart showing expense distribution across categories
- **Anomaly Alerts**: Highlights suspicious transactions that deviate from normal patterns
- **ML Predictions**: Displays forecasted spending for each category

## Prerequisites

- Python 3.7+
- MySQL Server 8.0+
- Required Python packages:
  - `pygame`
  - `mysql-connector-python`
  - `numpy`
  - `scipy`

## Installation

1. **Clone or download the project files**

2. **Install required Python packages**:
```bash
pip install pygame mysql-connector-python numpy scipy
```

3. **Set up MySQL Database**:
```sql
CREATE DATABASE expensetracker;
USE expensetracker;

CREATE TABLE transactions (
    id INT PRIMARY KEY,
    amount DECIMAL(10, 2) NOT NULL,
    category VARCHAR(100) NOT NULL,
    expense_date DATE NOT NULL,
    des VARCHAR(255)
);
```

4. **Configure Database Connection**:
   
   Update the `DB_CONFIG` dictionary in the code with your MySQL credentials:
```python
DB_CONFIG = {
    'host': 'localhost',
    'user': 'your_username',
    'password': 'your_password',
    'database': 'expensetracker'
}
```

## Usage

Run the application:
```bash
python expense_tracker.py
```

### Interface Controls

**Adding a Transaction**:
1. Enter ID, Amount, Category, and Description in the input fields
2. Click the "Add" button (green)
3. Transaction is automatically saved with today's date

**Deleting a Transaction**:
1. Enter the transaction ID
2. Click the "Delete" button (red)

**Updating Transaction Amount**:
1. Enter the transaction ID in the ID field
2. Enter the new amount in the "New amount" field
3. Click the "Update" button (yellow)

**Filtering Transactions**:
1. Enter a category name in the filter field
2. Click "Filter" to view only that category
3. Click "Show All" to reset the filter

**Scrolling**: Use mouse wheel to scroll through transaction history

## How ML Features Work

### Anomaly Detection
- Analyzes spending patterns per category
- Calculates mean and standard deviation for each category
- Flags transactions that are 2+ standard deviations from the mean
- Displays Z-score (statistical deviation measure) for each anomaly

### Monthly Predictions
- Groups transactions by category and month
- Uses linear regression to identify spending trends
- Predicts next month's expected spending per category
- Provides confidence score (R² value) for each prediction
- Calculates 3-month average for reference

## Technical Details

### Architecture
- **Frontend**: Pygame-based GUI with custom UI components
- **Backend**: MySQL database for persistent storage
- **ML Engine**: NumPy and SciPy for statistical analysis

### Key Components
- `DB` class: Handles all database operations
- `detect_anomalies()`: Statistical anomaly detection using Z-scores
- `predict_monthly_expenses()`: Linear regression-based forecasting
- Custom UI classes: `Button`, `InputBox` for interactive elements

## Color Scheme
- Primary Blue: Actions and highlights
- Success Green: Confirmations and positive trends
- Danger Red: Deletions and anomalies
- Warning Yellow: Updates and caution areas

## Performance
- Runs at 60 FPS for smooth interactions
- Efficient scrolling for large transaction lists
- Real-time ML calculations on data refresh

## Troubleshooting

**Database Connection Error**:
- Verify MySQL server is running
- Check credentials in `DB_CONFIG`
- Ensure database and table exist

**No Predictions/Anomalies**:
- Need at least 2-3 months of data for predictions
- Need at least 3 transactions per category for anomaly detection

**Display Issues**:
- Ensure screen resolution supports 1200x750 window
- Update graphics drivers if rendering is slow

## Future Enhancements
- Export data to CSV/Excel
- Budget setting and alerts
- Multi-user support
- Advanced ML models (LSTM for time series)
- Mobile app version

## License
This project is available for educational and personal use.

## Author
Built with Python, Pygame, and Machine Learning
