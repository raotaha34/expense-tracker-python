import sqlite3
from datetime import datetime
 
CATEGORIES = ["Food", "Transportation", "Education", "Shopping",
              "Bills and Utilities", "Entertainment", "Healthcare", "Others"]
 
 
class DatabaseManager:
    def __init__(self, db_name="expenses.db"):
        self.conn = sqlite3.connect(db_name)
        self.create_table()
 
    def create_table(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                transaction_id   INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_type TEXT NOT NULL,
                amount           REAL NOT NULL,
                category         TEXT,
                description      TEXT,
                date             TEXT NOT NULL
            )""")
        self.conn.commit()
 
    def insert(self, t_type, amount, category, description, date):
        self.conn.execute(
            "INSERT INTO transactions (transaction_type, amount, category, description, date) "
            "VALUES (?, ?, ?, ?, ?)", (t_type, amount, category, description, date))
        self.conn.commit()
 
    def fetch(self, where="", params=()):
        sql = ("SELECT transaction_id, transaction_type, amount, category, description, date "
               "FROM transactions " + where + " ORDER BY date, transaction_id")
        return self.conn.execute(sql, params).fetchall()
 
    def total(self, t_type, month=None):
        sql = "SELECT COALESCE(SUM(amount), 0) FROM transactions WHERE transaction_type = ?"
        params = [t_type]
        if month:
            sql += " AND date LIKE ?"
            params.append(month + "%")
        return self.conn.execute(sql, params).fetchone()[0]
 
    def category_totals(self, month):
        return self.conn.execute(
            "SELECT category, SUM(amount) FROM transactions "
            "WHERE transaction_type = 'Expense' AND date LIKE ? "
            "GROUP BY category ORDER BY SUM(amount) DESC", (month + "%",)).fetchall()
 
    def delete(self, transaction_id):
        cur = self.conn.execute("DELETE FROM transactions WHERE transaction_id = ?", (transaction_id,))
        self.conn.commit()
        return cur.rowcount
 
    def close(self):
        self.conn.close()
 
 
class ExpenseTracker:
    def __init__(self, db):
        self.db = db
 
    def ask_amount(self):
        while True:
            try:
                amount = float(input("Amount (Rs.): ").replace(",", ""))
                if amount > 0:
                    return amount
            except ValueError:
                pass
            print("Invalid amount. Enter a number greater than 0.")
 
    def ask_date(self, prompt="Date (YYYY-MM-DD, Enter for today): "):
        while True:
            text = input(prompt).strip()
            if not text:
                return datetime.now().strftime("%Y-%m-%d")
            try:
                return datetime.strptime(text, "%Y-%m-%d").strftime("%Y-%m-%d")
            except ValueError:
                print("Invalid date format. Use YYYY-MM-DD.")
 
    def ask_category(self):
        print("\nCategories:", *[f"  {i}. {c}" for i, c in enumerate(CATEGORIES, 1)], sep="\n")
        while True:
            choice = input("Select category number: ").strip()
            if choice.isdigit() and 1 <= int(choice) <= len(CATEGORIES):
                return CATEGORIES[int(choice) - 1]
            print("Invalid category. Try again.")
 
    def ask_description(self):
        return input("Description: ").strip() or "No description"
 
    def add_income(self):
        print("\n--- Add Income ---")
        amount, date = self.ask_amount(), self.ask_date()
        self.db.insert("Income", amount, "Income", self.ask_description(), date)
        print("Income recorded successfully.")
 
    def add_expense(self):
        print("\n--- Add Expense ---")
        category = self.ask_category()
        amount, date = self.ask_amount(), self.ask_date()
        self.db.insert("Expense", amount, category, self.ask_description(), date)
        print("Expense recorded successfully.")
 
    def show_rows(self, rows):
        if not rows:
            return print("No transactions found.")
        print(f"\n{'ID':<5}{'Type':<9}{'Amount':>12}  {'Category':<20}{'Date':<12}Description")
        print("-" * 75)
        for tid, kind, amt, cat, desc, date in rows:
            print(f"{tid:<5}{kind:<9}{amt:>12,.2f}  {cat:<20}{date:<12}{desc}")
 
    def view_all(self):
        self.show_rows(self.db.fetch())
 
    def view_income(self):
        print(f"\nTotal Income: Rs. {self.db.total('Income'):,.2f}")
    def view_expenses(self):
        print(f"\nTotal Expenses: Rs. {self.db.total('Expense'):,.2f}")
 
    def check_balance(self):
        income, expense = self.db.total("Income"), self.db.total("Expense")
        print("\n========== FINANCIAL SUMMARY ==========\n"
              f"Total Income:       Rs. {income:,.2f}\n"
              f"Total Expenses:     Rs. {expense:,.2f}\n"
              f"Available Balance:  Rs. {income - expense:,.2f}\n"
              "\n=======================================")
 
    def monthly_report(self):
        month = input("Month (YYYY-MM, Enter for current month): ").strip()
        month = month or datetime.now().strftime("%Y-%m")
        try:
            datetime.strptime(month, "%Y-%m")
        except ValueError:
            return print("Invalid month format. Use YYYY-MM.")
        income, expense = self.db.total("Income", month), self.db.total("Expense", month)
        print(f"\n===== MONTHLY REPORT: {month} =====\n"
              f"Income:    Rs. {income:,.2f}\n"
              f"Expenses:  Rs. {expense:,.2f}\n"
              f"Net:       Rs. {income - expense:,.2f}")
        rows = self.db.category_totals(month)
        if rows:
            print("\nExpenses by category:")
            for cat, amt in rows:
                print(f"  {cat:<20} Rs. {amt:>10,.2f}  ({amt / expense * 100:.1f}%)")
 
    def search(self):
        choice = input("\n1. Search by category\n2. Search by date\nChoice: ").strip()
        if choice == "1":
            self.show_rows(self.db.fetch("WHERE category = ?", (self.ask_category(),)))
        elif choice == "2":
            self.show_rows(self.db.fetch("WHERE date = ?", (self.ask_date("Date (YYYY-MM-DD): "),)))
        else:
            print("Invalid choice.")
 
    def delete(self):
        self.view_all()
        value = input("\nEnter transaction ID to delete: ").strip()
        if not value.isdigit():
            return print("Invalid ID.")
        print("Transaction deleted." if self.db.delete(int(value))
              else "No transaction found with that ID.")
 
 
def main():
    db = DatabaseManager()
    app = ExpenseTracker(db)
    actions = {"1": app.add_income, "2": app.add_expense, "3": app.view_all,
               "4": app.view_income, "5": app.view_expenses, "6": app.check_balance,
               "7": app.monthly_report, "8": app.search, "9": app.delete}
    while True:
        print("\n" + "=" * 40 + "\n  PERSONAL FINANCE & EXPENSE MANAGEMENT\n" + "=" * 40)
        print("\n1. Add Income\n2. Add Expense\n3. View All Transactions\n"
              "4. View Total Income\n5. View Total Expenses\n6. Check Available Balance\n"
              "7. Monthly Expense Report\n8. Search Transaction\n9. Delete Transaction\n0. Exit")
        choice = input("\nEnter your choice: ").strip()
        if choice == "0":
            print("Goodbye!")
            db.close()
            break
        action = actions.get(choice)
        if action is None:
            print("Invalid choice. Please select 0-9.")
            continue
        try:
            action()
        except sqlite3.Error as err:
            print(f"Database error: {err}")
        except (KeyboardInterrupt, EOFError):
            print("\nCancelled.")
 
 
if __name__ == "__main__":
    main()
