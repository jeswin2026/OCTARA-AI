"""
Module 4: Report Generation Module
Generates structured financial summary reports.
"""

from datetime import datetime


class ReportGenerator:
    """Creates human-readable financial reports from analyzed data."""

    def generate_summary_report(
        self,
        total_income: float,
        total_expenses: float,
        savings: float,
        category_breakdown: dict
    ) -> dict:
        """
        Build a summary report dictionary for the dashboard.

        Args:
            total_income       (float): Total recorded income.
            total_expenses     (float): Total recorded expenses.
            savings            (float): Net savings (income - expenses).
            category_breakdown (dict):  Category-wise spending totals.

        Returns:
            dict: Structured report data.
        """
        # Calculate savings percentage
        savings_pct = (savings / total_income * 100) if total_income > 0 else 0.0

        # Calculate expense percentage of income
        expense_pct = (total_expenses / total_income * 100) if total_income > 0 else 0.0

        # Build category percentages (of total expenses)
        category_percentages = {}
        for category, amount in category_breakdown.items():
            pct = (amount / total_expenses * 100) if total_expenses > 0 else 0.0
            category_percentages[category] = round(pct, 1)

        # Determine financial health status
        if total_income == 0:
            health_status = "No Data"
            health_color  = "gray"
        elif savings_pct >= 20:
            health_status = "Excellent"
            health_color  = "green"
        elif savings_pct >= 10:
            health_status = "Good"
            health_color  = "blue"
        elif savings_pct >= 0:
            health_status = "Fair"
            health_color  = "yellow"
        else:
            health_status = "Critical"
            health_color  = "red"

        return {
            'generated_at':         datetime.now().strftime('%B %d, %Y at %I:%M %p'),
            'total_income':         total_income,
            'total_expenses':       total_expenses,
            'savings':              savings,
            'savings_pct':          round(savings_pct, 1),
            'expense_pct':          round(expense_pct, 1),
            'category_breakdown':   category_breakdown,
            'category_percentages': category_percentages,
            'health_status':        health_status,
            'health_color':         health_color,
            'top_category': max(category_breakdown, key=category_breakdown.get)
                            if category_breakdown else 'N/A',
        }

    def generate_category_report(self, category: str, expenses: list) -> dict:
        """
        Generate a detailed report for a single expense category.

        Args:
            category (str):  The category name.
            expenses (list): List of expense records in this category.

        Returns:
            dict: Category-specific report.
        """
        total = sum(e['amount'] for e in expenses)
        count = len(expenses)
        avg   = (total / count) if count > 0 else 0.0

        return {
            'category':    category,
            'total':       round(total, 2),
            'count':       count,
            'average':     round(avg, 2),
            'expenses':    expenses,
        }
