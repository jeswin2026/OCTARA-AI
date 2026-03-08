"""
Module 3: Budget Analysis Module
Analyzes financial data, detects patterns, and generates AI-powered recommendations.
"""

from collections import defaultdict
from datetime import datetime, timedelta
import statistics


RECOMMENDED_LIMITS = {
    'Housing':              0.30,
    'Food & Dining':        0.15,
    'Transportation':       0.10,
    'Healthcare':           0.08,
    'Entertainment':        0.05,
    'Shopping':             0.10,
    'Education':            0.10,
    'Utilities':            0.08,
    'Savings & Investment': 0.20,
    'Other':                0.05,
}


class BudgetAnalyzer:

    def calculate_total_income(self, income_records: list) -> float:
        return round(sum(r['amount'] for r in income_records), 2)

    def calculate_total_expenses(self, expense_records: list) -> float:
        return round(sum(r['amount'] for r in expense_records), 2)

    def calculate_savings(self, total_income: float, total_expenses: float) -> float:
        return round(total_income - total_expenses, 2)

    def get_category_breakdown(self, expense_records: list) -> dict:
        breakdown = defaultdict(float)
        for record in expense_records:
            breakdown[record['category']] += record['amount']
        return dict(
            sorted(
                {k: round(v, 2) for k, v in breakdown.items()}.items(),
                key=lambda x: x[1], reverse=True
            )
        )

    def get_daily_spending(self, expense_records: list) -> dict:
        """Returns {date_str: total_amount} for all dates."""
        daily = defaultdict(float)
        for r in expense_records:
            daily[r['date']] += r['amount']
        return {k: round(v, 2) for k, v in sorted(daily.items())}

    def get_monthly_spending(self, expense_records: list) -> dict:
        """Returns {YYYY-MM: total_amount}."""
        monthly = defaultdict(float)
        for r in expense_records:
            monthly[r['date'][:7]] += r['amount']
        return {k: round(v, 2) for k, v in sorted(monthly.items())}

    def get_weekly_spending(self, expense_records: list) -> dict:
        """Returns last 4 weeks spending."""
        weekly = defaultdict(float)
        for r in expense_records:
            try:
                d = datetime.strptime(r['date'], '%Y-%m-%d')
                # ISO week
                week_label = d.strftime('%Y-W%W')
                weekly[week_label] += r['amount']
            except Exception:
                pass
        return {k: round(v, 2) for k, v in sorted(weekly.items())}

    def get_todays_spending(self, expense_records: list) -> float:
        today = datetime.now().strftime('%Y-%m-%d')
        return round(sum(r['amount'] for r in expense_records if r['date'] == today), 2)

    def get_this_month_spending(self, expense_records: list) -> float:
        month = datetime.now().strftime('%Y-%m')
        return round(sum(r['amount'] for r in expense_records if r['date'].startswith(month)), 2)

    def detect_spending_patterns(self, expense_records: list) -> list:
        patterns = []
        if not expense_records:
            return ["No expense data available yet to detect patterns."]

        monthly_totals = defaultdict(float)
        for record in expense_records:
            monthly_totals[record['date'][:7]] += record['amount']

        if len(monthly_totals) >= 2:
            months = sorted(monthly_totals.keys())
            last   = monthly_totals[months[-1]]
            prev   = monthly_totals[months[-2]]
            change = ((last - prev) / prev * 100) if prev > 0 else 0
            if change > 20:
                patterns.append(f"📈 Spending increased by {change:.1f}% compared to last month.")
            elif change < -20:
                patterns.append(f"📉 Spending decreased by {abs(change):.1f}% compared to last month — great job!")
            else:
                patterns.append(f"➡️ Spending is relatively stable month-over-month ({change:+.1f}%).")

        category_totals = defaultdict(float)
        for record in expense_records:
            category_totals[record['category']] += record['amount']
        if category_totals:
            top_cat = max(category_totals, key=category_totals.get)
            patterns.append(f"🏆 Highest spending category: {top_cat} (${category_totals[top_cat]:,.2f})")

        category_counts = defaultdict(int)
        for record in expense_records:
            category_counts[record['category']] += 1
        if category_counts:
            most_frequent = max(category_counts, key=category_counts.get)
            patterns.append(f"🔁 Most frequent transactions: {most_frequent} ({category_counts[most_frequent]} entries)")

        # Detect unusual daily spikes
        daily = defaultdict(float)
        for r in expense_records:
            daily[r['date']] += r['amount']
        if len(daily) >= 5:
            amounts = list(daily.values())
            avg = statistics.mean(amounts)
            std = statistics.stdev(amounts) if len(amounts) > 1 else 0
            spikes = {d: v for d, v in daily.items() if v > avg + 2 * std}
            if spikes:
                spike_date = max(spikes, key=spikes.get)
                patterns.append(f"⚡ Unusual spike detected on {spike_date}: ${spikes[spike_date]:,.2f} (well above average ${avg:,.2f})")

        return patterns

    def detect_unusual_spending(self, expense_records: list) -> list:
        """Detect anomalous spending for notifications."""
        alerts = []
        if len(expense_records) < 5:
            return alerts

        daily = defaultdict(float)
        for r in expense_records:
            daily[r['date']] += r['amount']

        amounts = list(daily.values())
        avg = statistics.mean(amounts)
        std = statistics.stdev(amounts) if len(amounts) > 1 else 0
        threshold = avg + 2 * std

        today = datetime.now().strftime('%Y-%m-%d')
        if today in daily and daily[today] > threshold:
            alerts.append({
                'type': 'unusual_spending',
                'level': 'warning',
                'message': f"⚡ Unusual spending detected today: ${daily[today]:,.2f} (avg daily: ${avg:,.2f})"
            })

        return alerts

    def predict_monthly_spending(self, expense_records: list) -> dict:
        """Predict end-of-month spending based on current pace."""
        if not expense_records:
            return {}

        now = datetime.now()
        month_prefix = now.strftime('%Y-%m')
        days_in_month = 30
        day_of_month = now.day

        month_expenses = [r for r in expense_records if r['date'].startswith(month_prefix)]
        spent_so_far = sum(r['amount'] for r in month_expenses)

        if day_of_month == 0:
            return {}

        daily_rate = spent_so_far / day_of_month
        predicted_total = daily_rate * days_in_month

        return {
            'spent_so_far': round(spent_so_far, 2),
            'daily_rate': round(daily_rate, 2),
            'predicted_total': round(predicted_total, 2),
            'days_remaining': days_in_month - day_of_month,
            'predicted_remaining': round(daily_rate * (days_in_month - day_of_month), 2),
        }

    def check_budget_limit_alerts(self, expense_records: list, budget_settings: dict,
                                   total_income: float) -> list:
        """Check if spending is crossing 80% or 100% of budget limits."""
        alerts = []
        if not budget_settings:
            return alerts

        monthly_breakdown = defaultdict(float)
        month_prefix = datetime.now().strftime('%Y-%m')
        for r in expense_records:
            if r['date'].startswith(month_prefix):
                monthly_breakdown[r['category']] += r['amount']

        for category, limit in budget_settings.items():
            if limit and limit > 0:
                spent = monthly_breakdown.get(category, 0)
                pct = spent / limit * 100
                if pct >= 100:
                    alerts.append({
                        'type': 'budget_exceeded',
                        'level': 'critical',
                        'category': category,
                        'message': f"🚨 {category} budget EXCEEDED: ${spent:,.2f} of ${limit:,.2f} limit ({pct:.0f}%)"
                    })
                elif pct >= 80:
                    alerts.append({
                        'type': 'budget_warning',
                        'level': 'warning',
                        'category': category,
                        'message': f"⚠️ {category} at {pct:.0f}% of budget: ${spent:,.2f} of ${limit:,.2f} limit"
                    })

        return alerts

    def get_recommendations(self, total_income: float, total_expenses: float,
                             category_breakdown: dict) -> list:
        recommendations = []
        if total_income == 0:
            recommendations.append("💡 Add your income data to receive personalized recommendations.")
            return recommendations

        savings_rate = (total_income - total_expenses) / total_income * 100
        if savings_rate < 0:
            recommendations.append("🚨 You are spending more than you earn. Reduce discretionary spending immediately.")
        elif savings_rate < 10:
            recommendations.append(f"⚠️ Your savings rate is only {savings_rate:.1f}%. Aim for at least 20%.")
        elif savings_rate < 20:
            recommendations.append(f"👍 Savings rate: {savings_rate:.1f}%. Good, but try to reach 20%.")
        else:
            recommendations.append(f"✅ Excellent savings rate of {savings_rate:.1f}%! Keep it up.")

        for category, spent in category_breakdown.items():
            limit = RECOMMENDED_LIMITS.get(category, 0.10)
            recommended_max = total_income * limit
            if spent > recommended_max:
                over_by = spent - recommended_max
                recommendations.append(
                    f"💸 {category}: ${spent:,.2f} spent — ${over_by:,.2f} over the recommended "
                    f"${recommended_max:,.2f} ({limit*100:.0f}% of income)."
                )

        if category_breakdown.get('Savings & Investment', 0) == 0:
            recommendations.append("💰 Consider adding a 'Savings & Investment' entry to build your emergency fund.")

        # AI-style savings suggestions
        entertainment = category_breakdown.get('Entertainment', 0)
        if entertainment > 0 and total_income > 0 and entertainment / total_income > 0.05:
            recommendations.append(f"🎬 Entertainment spending (${entertainment:,.2f}) is above 5% of income. Consider a monthly cap.")

        dining = category_breakdown.get('Food & Dining', 0)
        if dining > 0 and total_income > 0 and dining / total_income > 0.15:
            recommendations.append(f"🍽️ Food & Dining (${dining:,.2f}) is high. Cooking at home more often could save significantly.")

        if not recommendations:
            recommendations.append("✅ Your budget looks healthy across all categories!")

        return recommendations

    def get_savings_suggestions(self, total_income: float, category_breakdown: dict) -> list:
        """AI-generated savings tips based on spending patterns."""
        suggestions = []
        if not category_breakdown or total_income == 0:
            return ["Add income and expense data to get personalized savings suggestions."]

        # Find top 3 spending categories
        top_cats = sorted(category_breakdown.items(), key=lambda x: x[1], reverse=True)[:3]
        for cat, amount in top_cats:
            pct = amount / total_income * 100
            limit_pct = RECOMMENDED_LIMITS.get(cat, 0.10) * 100
            if pct > limit_pct:
                reduction = amount * 0.10
                suggestions.append(
                    f"💡 Reducing {cat} spending by 10% could save you ${reduction:,.2f} per period."
                )

        savings_gap = total_income * 0.20 - category_breakdown.get('Savings & Investment', 0)
        if savings_gap > 0:
            suggestions.append(f"🏦 Increasing savings by ${savings_gap:,.2f} would hit the recommended 20% savings rate.")

        if not suggestions:
            suggestions.append("✅ Your spending is well-optimized. Consider investing extra savings!")

        return suggestions
