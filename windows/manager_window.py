from PyQt6.QtWidgets import (
    QDialog, QMessageBox, QTableWidgetItem,
    QPushButton, QVBoxLayout, QHBoxLayout,
    QWidget, QDialogButtonBox, QFormLayout, QLabel
)

from PyQt6.QtCore import Qt
from PyQt6.uic import loadUi
import db
import os
from windows.employee_window import EmployeeWindow, SalaryDetailDialog

try:
    import pandas as pd
    PANDAS_OK = True
except ImportError:
    PANDAS_OK = False


def set_table_row(table, row, values):
    for col, val in enumerate(values):
        item = QTableWidgetItem(str(val) if val is not None else '')
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        table.setItem(row, col, item)


class ManagerWindow(EmployeeWindow):
    """
    部门负责人窗口：继承普通职员窗口的全部功能，
    并在左侧导航额外增加「部门管理」标签（Page 4）。
    """
    def __init__(self, emp_name, emp_id, dept_id):
        # 先调用父类 __init__，但加载的是 manager_window.ui
        # 父类 __init__ 里调用了 loadUi，这里我们要覆盖它
        # 所以我们用 super().__init__ 的骨架，手动重写 UI 加载
        from PyQt6.QtWidgets import QMainWindow
        QMainWindow.__init__(self)

        base_path = os.path.dirname(os.path.abspath(__file__))
        ui_path = os.path.join(base_path, '..', 'ui', 'manager_window.ui')
        loadUi(ui_path, self)  # 将 UI 文件转换为代码中的窗口界面

        self.emp_id   = emp_id
        self.emp_name = emp_name
        self.dept_id  = dept_id
        self.welcome_label.setText(f'你好，{emp_name}（部门负责人）')

        # 获取 UserID
        try:
            row = db.execute_one("SELECT UserID FROM UserAccount WHERE EmpID=?", (emp_id,))
            self.user_id = row[0] if row else None
        except Exception:
            self.user_id = None

        # 导航：前4个和职员相同，第5个是部门管理
        self.btn_info.clicked.connect(lambda: self._switch(0))
        self.btn_salary.clicked.connect(lambda: self._switch(1))
        self.btn_attendance.clicked.connect(lambda: self._switch(2))
        self.btn_security.clicked.connect(lambda: self._switch(3))
        self.btn_dept_mgr.clicked.connect(lambda: self._switch(4))
        self.btn_logout.clicked.connect(self.handle_logout)

        # 个人信息编辑按钮（复用父类方法）
        self.btn_edit_name.clicked.connect(lambda: self.edit_field('EmpName', '姓名', self.value_name.text()))
        self.btn_edit_gender.clicked.connect(lambda: self.edit_field('Gender', '性别', self.value_gender.text(), 'gender'))
        self.btn_edit_birth.clicked.connect(lambda: self.edit_field('BirthDate', '出生日期', self.value_birth.text()))
        self.btn_edit_phone.clicked.connect(lambda: self.edit_field('Phone', '电话号码', self.value_phone.text()))
        self.btn_edit_addr.clicked.connect(lambda: self.edit_field('Address', '家庭地址', self.value_addr.text()))

        # 工资
        self.btn_salary_filter.clicked.connect(self.load_salary)
        self.btn_export_salary.clicked.connect(self.export_salary)
        self.btn_print_salary.clicked.connect(self.print_salary)

        # 安全
        self.btn_change_pwd.clicked.connect(self.change_password)
        self.btn_edit_security.clicked.connect(self.edit_security)

        # 部门管理（负责人专属）
        self.btn_dept_search.clicked.connect(self.search_dept_emp)
        self.btn_dept_reset.clicked.connect(self.load_dept_emp)
        self.btn_print_payroll.clicked.connect(self.print_payroll)
        self.btn_print_summary.clicked.connect(self.print_summary)

        # 初始加载
        self.load_info()
        self.load_salary()
        self.load_attendance()
        self.load_security()
        self.load_dept_emp()

    def _switch(self, index):
        self.stackedWidget.setCurrentIndex(index)

    def handle_logout(self):
        reply = QMessageBox.question(self, '退出', '确定要退出登录吗？',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            from windows.login_window import LoginWindow
            self._login = LoginWindow()
            self._login.show()
            self.close()

    # ══════════════════════════════════════════════════════
    # 部门管理（负责人版）
    # ══════════════════════════════════════════════════════

    def _fetch_dept_emp(self, keyword=''):
        """查询本部门职员及其最新月份实发工资"""
        sql = """
            SELECT e.EmpID, e.EmpName, e.Gender,
                   v.SalaryMonth,
                   v.BaseSalary, v.Allowance, v.Tax, v.Insurance, v.HousingFund,
                   v.WaterFee, v.GasFee, v.RentFee, v.UnionFee,
                   v.NetSalary
            FROM Employee e
            LEFT JOIN View_Salary_Detail v ON e.EmpID = v.EmpID
                AND v.SalaryMonth = (
                    SELECT MAX(v2.SalaryMonth) 
                    FROM View_Salary_Detail v2 
                    WHERE v2.EmpID = e.EmpID
                )
            WHERE e.DeptID = ? AND e.EmpName LIKE ?
            ORDER BY e.EmpID
        """
        return db.execute_query(sql, (self.dept_id, f'%{keyword}%'))

    def load_dept_emp(self):
        try:
            rows = self._fetch_dept_emp()
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_dept_table(rows)

    def search_dept_emp(self):
        kw = self.dept_search_input.text().strip()
        try:
            rows = self._fetch_dept_emp(kw)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_dept_table(rows)

    def _render_dept_table(self, rows):
        t = self.dept_emp_table
        t.setRowCount(len(rows)+1)

        t.setColumnCount(5)
        t.setHorizontalHeaderLabels(['职员编号', '姓名', '性别', '实发工资', '工资详情'])

        self._dept_rows = rows   # 供打印使用

        total_salary=0.0
        count=len(rows)

        for i, r in enumerate(rows):
            emp_id, name, gender = r[0], r[1], r[2]
            net = r[13] if r[13] is not None else 0.0
            total_salary+=net;

            set_table_row(t, i, [emp_id, name, gender or '', f'{net:.2f}'])

            # 操作列：点击「详情」弹出工资构成
            cell = QWidget()
            lay  = QHBoxLayout(cell)
            lay.setContentsMargins(2, 2, 2, 2)

            btn_detail = QPushButton('工资详情')
            btn_detail.setFixedHeight(24)
            row_data = (r[3], r[4], r[5], r[6], r[7], r[8], r[9], r[10], r[11], r[12], net)
            btn_detail.clicked.connect(lambda _, rd=row_data: SalaryDetailDialog(self, rd).exec())
            lay.addWidget(btn_detail)
            t.setCellWidget(i, 4, cell)


        t.resizeColumnsToContents()

    # ══════════════════════════════════════════════════════
    # 打印功能（导出 Excel）
    # ══════════════════════════════════════════════════════
    def _get_dept_name(self):
        try:
            row = db.execute_one("SELECT DeptName FROM Department WHERE DeptID=?", (self.dept_id,))
            return row[0] if row else '未知部门'
        except Exception:
            return '未知部门'

    def print_payroll(self):
        """打印工资发放表：每位职员一行，包含各项明细"""
        if not PANDAS_OK:
            QMessageBox.warning(self, '提示', '请先安装 pandas 和 openpyxl：\npip install pandas openpyxl')
            return

        try:
            rows = db.execute_query("""
                SELECT e.EmpID, e.EmpName, e.Gender, e.Position,
                       s.SalaryMonth, s.BaseSalary, s.Allowance,
                       s.Tax, s.Insurance, s.HousingFund,
                       s.WaterFee, s.GasFee, s.RentFee, s.UnionFee,
                       (s.BaseSalary + s.Allowance - s.Tax - s.Insurance - s.HousingFund
                        - s.WaterFee - s.GasFee - s.RentFee - s.UnionFee) AS NetSalary
                FROM Employee e
                JOIN Salary s ON e.EmpID = s.EmpID
                WHERE e.DeptID = ?
                ORDER BY s.SalaryMonth DESC, e.EmpID
            """, (self.dept_id,))
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e)); return

        if not rows:
            QMessageBox.information(self, '提示', '本部门暂无工资数据。'); return

        from PyQt6.QtWidgets import QFileDialog
        dept_name = self._get_dept_name()
        path, _ = QFileDialog.getSaveFileName(
            self, '导出工资发放表', f'{dept_name}_工资发放表.xlsx', 'Excel文件 (*.xlsx)'
        )
        if not path:
            return

        cols = ['职员编号', '姓名', '性别', '职位', '月份',
                '基本工资', '津贴', '税费', '保险', '公积金',
                '水费', '煤气费', '房租', '会费', '实发工资']
        import pandas as pd
        df = pd.DataFrame([list(r) for r in rows], columns=cols)
        try:
            df.to_excel(path, index=False)
            QMessageBox.information(self, '导出成功', f'工资发放表已导出至：\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))

    def print_summary(self):
        """打印工资汇总表：按月份汇总"""
        if not PANDAS_OK:
            QMessageBox.warning(self, '提示', '请先安装 pandas 和 openpyxl：\npip install pandas openpyxl')
            return

        try:
            rows = db.execute_query("""
                SELECT s.SalaryMonth,
                       COUNT(e.EmpID) AS HeadCount,
                       SUM(s.BaseSalary) AS TotalBase,
                       SUM(s.Allowance) AS TotalAllow,
                       SUM(s.Tax + s.Insurance + s.HousingFund +
                           s.WaterFee + s.GasFee + s.RentFee + s.UnionFee) AS TotalDeduct,
                       SUM(s.BaseSalary + s.Allowance - s.Tax - s.Insurance - s.HousingFund
                           - s.WaterFee - s.GasFee - s.RentFee - s.UnionFee) AS TotalNet
                FROM Salary s
                JOIN Employee e ON s.EmpID = e.EmpID
                WHERE e.DeptID = ?
                GROUP BY s.SalaryMonth
                ORDER BY s.SalaryMonth DESC
            """, (self.dept_id,))
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e)); return

        if not rows:
            QMessageBox.information(self, '提示', '本部门暂无工资数据。'); return

        from PyQt6.QtWidgets import QFileDialog
        dept_name = self._get_dept_name()
        path, _ = QFileDialog.getSaveFileName(
            self, '导出工资汇总表', f'{dept_name}_工资汇总表.xlsx', 'Excel文件 (*.xlsx)'
        )
        if not path:
            return

        cols = ['月份', '发放人数', '基本工资合计', '津贴合计', '扣款合计', '实发工资合计']
        import pandas as pd
        df = pd.DataFrame([list(r) for r in rows], columns=cols)
        try:
            df.to_excel(path, index=False)
            QMessageBox.information(self, '导出成功', f'工资汇总表已导出至：\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))
