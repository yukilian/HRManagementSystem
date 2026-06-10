from PyQt6.QtWidgets import (
    QMainWindow, QDialog, QMessageBox, QTableWidgetItem,
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QComboBox, QDialogButtonBox, QFormLayout, QWidget
)
from PyQt6.QtCore import Qt
from PyQt6.uic import loadUi
import db
import os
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


# 弹窗：单字段编辑
class SingleFieldDialog(QDialog):
    def __init__(self, parent=None, label='', current_value='', field_type='text'):
        super().__init__(parent)
        self.setWindowTitle(f'修改{label}')
        self.setFixedSize(300, 130)

        if field_type == 'gender':
            self.input_widget = QComboBox()
            self.input_widget.addItems(['男', '女'])
            if current_value in ['男', '女']:
                self.input_widget.setCurrentText(current_value)
            self._is_combo = True
        else:
            self.input_widget = QLineEdit(str(current_value) if current_value else '')
            self._is_combo = False

        form = QFormLayout()
        form.addRow(label + '：', self.input_widget)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    def get_value(self):
        if self._is_combo:
            return self.input_widget.currentText()
        return self.input_widget.text().strip()


# 弹窗：密保编辑
class SecurityEditDialog(QDialog):
    def __init__(self, parent=None, user_id=None, current_question='', current_answer=''):
        super().__init__(parent)
        self.user_id = user_id
        self.setWindowTitle('编辑密保')
        self.setFixedSize(360, 200)

        self.question_input = QLineEdit(current_question)
        self.old_answer_input = QLineEdit()
        self.new_answer_input = QLineEdit()
        self.old_answer_input.setPlaceholderText('请输入原答案（首次设置可不填）')
        self.new_answer_input.setPlaceholderText('请输入新答案')

        form = QFormLayout()
        form.addRow('密保问题：',   self.question_input)
        form.addRow('原答案验证：', self.old_answer_input)
        form.addRow('新答案：',     self.new_answer_input)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

        self._current_answer = current_answer

    def validate_and_get(self):
        old = self.old_answer_input.text().strip()
        new = self.new_answer_input.text().strip()
        question = self.question_input.text().strip()

        # 数据库存的是哈希值，需要对输入的原答案哈希后再比对
        if self._current_answer and db.hash_password(old) != self._current_answer:
            return None, '原答案不正确！'
        if not question or not new:
            return None, '密保问题和新答案不能为空！'
        # 返回哈希后的新答案
        return {'question': question, 'answer': db.hash_password(new)}, None


# 弹窗：工资详情
class SalaryDetailDialog(QDialog):
    def __init__(self, parent=None, row_data=None):
        super().__init__(parent)
        self.setWindowTitle('工资详情')
        self.setFixedSize(300, 380)

        if not row_data:
            return

        month, base, allow, tax, ins, fund, water, gas, rent, union, net = row_data

        form = QFormLayout()
        form.addRow('月份：',     QLabel(str(month)))
        form.addRow('─' * 20,    QLabel(''))
        form.addRow('基本工资：', QLabel(f'{base:.2f}'))
        form.addRow('津贴：',     QLabel(f'{allow:.2f}'))
        form.addRow('─' * 20,    QLabel(''))
        form.addRow('税费：',     QLabel(f'-{tax:.2f}'))
        form.addRow('保险：',     QLabel(f'-{ins:.2f}'))
        form.addRow('公积金：',   QLabel(f'-{fund:.2f}'))
        form.addRow('水费：',     QLabel(f'-{water:.2f}'))
        form.addRow('煤气费：',   QLabel(f'-{gas:.2f}'))
        form.addRow('房租：',     QLabel(f'-{rent:.2f}'))
        form.addRow('会费：',     QLabel(f'-{union:.2f}'))
        form.addRow('─' * 20,    QLabel(''))
        net_label = QLabel(f'<b>{net:.2f} 元</b>')
        form.addRow('实发工资：', net_label)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.button(QDialogButtonBox.StandardButton.Close).setText("关闭")

        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)


# 普通职员主窗口
class EmployeeWindow(QMainWindow):
    def __init__(self, emp_name, emp_id):
        super().__init__()

        base_path = os.path.dirname(os.path.abspath(__file__))
        ui_path = os.path.join(base_path, '..', 'ui', 'employee_window.ui')
        loadUi(ui_path, self)  # 将 UI 文件转换为代码中的窗口界面

        self.emp_id = emp_id
        self.emp_name = emp_name
        self.welcome_label.setText(f'你好，{emp_name}')

        # 获取 UserID（用于修改密码/密保）
        try:
            row = db.execute_one("SELECT UserID FROM UserAccount WHERE EmpID=?", (emp_id,))
            self.user_id = row[0] if row else None
        except Exception:
            self.user_id = None

        # 导航
        self.btn_info.clicked.connect(lambda: self._switch(0))
        self.btn_salary.clicked.connect(lambda: self._switch(1))
        self.btn_attendance.clicked.connect(lambda: self._switch(2))
        self.btn_security.clicked.connect(lambda: self._switch(3))
        self.btn_logout.clicked.connect(self.handle_logout)

        # 个人信息编辑按钮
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

        # 初始加载
        self.load_info()
        self.load_salary()
        self.load_attendance()
        self.load_security()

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
    # 个人信息
    # ══════════════════════════════════════════════════════
    def load_info(self):
        try:
            row = db.execute_one("""
                SELECT e.EmpID, e.EmpName, e.Gender, e.BirthDate,
                       d.DeptName, e.Phone, e.Address, e.HireDate
                FROM Employee e
                LEFT JOIN Department d ON e.DeptID = d.DeptID
                WHERE e.EmpID = ?
            """, (self.emp_id,))
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        if not row:
            return

        self.value_empid.setText(str(row[0]))
        self.value_name.setText(row[1] or '')
        self.value_gender.setText(row[2] or '')
        self.value_birth.setText(str(row[3]) if row[3] else '')
        self.value_dept.setText(row[4] or '（未分配）')
        self.value_phone.setText(row[5] or '')
        self.value_addr.setText(row[6] or '')
        self.value_hire.setText(str(row[7]) if row[7] else '')

    def edit_field(self, column, label, current_value, field_type='text'):
        dlg = SingleFieldDialog(self, label=label, current_value=current_value, field_type=field_type)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_val = dlg.get_value()
        if not new_val:
            QMessageBox.warning(self, '提示', f'{label}不能为空！'); return
        try:
            db.execute_non_query(f"UPDATE Employee SET {column}=? WHERE EmpID=?", (new_val, self.emp_id))
            self.load_info()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    # ══════════════════════════════════════════════════════
    # 个人工资
    # ══════════════════════════════════════════════════════
    def load_salary(self):
        month = self.salary_month_filter.text().strip()
        month_clause = "AND s.SalaryMonth LIKE ?" if month else ""
        params = [self.emp_id]
        if month:
            params.append(f'%{month}%')
        try:
            rows = db.execute_query(f"""
                SELECT SalaryMonth, BaseSalary, Allowance, Tax, Insurance,
                       HousingFund, WaterFee, GasFee, RentFee, UnionFee, NetSalary
                FROM View_Salary_Detail
                WHERE EmpID = ? {month_clause}
                ORDER BY SalaryMonth DESC
            """, params)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        t = self.salary_table
        t.setRowCount(len(rows))
        t.setColumnCount(9)
        t.setHorizontalHeaderLabels(['月份', '基本工资', '津贴', '税费', '保险','公积金','其他','实发工资','详情'])

        for i, r in enumerate(rows):
            month_val = r[0]
            net       = r[10]
            set_table_row(t, i, [
                month_val,
                f'{r[1]:.2f}', f'{r[2]:.2f}', f'{r[3]:.2f}',
                f'{r[4]:.2f}', f'{r[5]:.2f}',
                f'{(r[6]+r[7]+r[8]+r[9]):.2f}',   # 其他扣款合计
                f'{net:.2f}' if net is not None else '0.00'
            ])
            # 详情按钮
            cell = QWidget()
            lay  = QHBoxLayout(cell)
            lay.setContentsMargins(2, 2, 2, 2)
            from PyQt6.QtWidgets import QPushButton
            btn = QPushButton('详情')
            btn.setFixedHeight(24)
            row_data = r
            btn.clicked.connect(lambda _, rd=row_data: SalaryDetailDialog(self, rd).exec())
            lay.addWidget(btn)
            t.setCellWidget(i, 8, cell)
        t.resizeColumnsToContents()
        self._salary_rows = rows   # 供导出使用

    #导出工资表
    def export_salary(self):
        if not PANDAS_OK:
            QMessageBox.warning(self, '提示', '请先安装 pandas 和 openpyxl：\npip install pandas openpyxl')
            return
        if not hasattr(self, '_salary_rows') or not self._salary_rows:
            QMessageBox.information(self, '提示', '没有可导出的工资数据。')
            return

        from PyQt6.QtWidgets import QFileDialog
        path, _ = QFileDialog.getSaveFileName(self, '导出工资表', f'{self.emp_name}_工资表.xlsx', 'Excel文件 (*.xlsx)')
        if not path:
            return

        cols = ['月份', '基本工资', '津贴', '税费', '保险', '公积金', '水费', '煤气费', '房租', '会费', '实发工资']
        data = [list(r) for r in self._salary_rows]
        df = pd.DataFrame(data, columns=cols)
        try:
            df.to_excel(path, index=False)
            QMessageBox.information(self, '导出成功', f'已导出至：\n{path}')
        except Exception as e:
            QMessageBox.critical(self, '导出失败', str(e))

    def print_salary(self):
        """打印 = 导出 Excel 后用系统默认程序打开"""
        self.export_salary()

    # ══════════════════════════════════════════════════════
    # 个人考勤历史
    # ══════════════════════════════════════════════════════
    def load_attendance(self):
        try:
            rows = db.execute_query("""
                SELECT WorkDate, Type, CheckInTime, CheckOutTime, Reason, Status
                FROM Attendance
                WHERE EmpID = ?
                ORDER BY WorkDate DESC
            """, (self.emp_id,))
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        t = self.att_table
        t.setRowCount(len(rows))

        t.setColumnCount(5)
        t.setHorizontalHeaderLabels(['日期', '考勤类型', '签到时间', '签退时间', '审核状态'])

        for i, r in enumerate(rows):
            set_table_row(t, i, [
                str(r[0]), r[1],
                str(r[2]) if r[2] else '',
                str(r[3]) if r[3] else '',
                r[5] or '待审核'
            ])
        t.resizeColumnsToContents()

    # ══════════════════════════════════════════════════════
    # 账号安全
    # ══════════════════════════════════════════════════════
    def load_security(self):
        if not self.user_id:
            return
        try:
            row = db.execute_one(
                "SELECT SecurityQuestion, SecurityAnswer FROM UserAccount WHERE UserID=?",
                (self.user_id,)
            )
        except Exception:
            return
        if row:
            self.value_sec_question.setText(row[0] or '（未设置）')
            # 答案是哈希值，不显示原文，只提示是否已设置
            self.value_sec_answer.setText('******' if row[1] else '（未设置）')

    def change_password(self):
        old = self.old_pwd_input.text().strip()
        new = self.new_pwd_input.text().strip()
        confirm = self.confirm_pwd_input.text().strip()

        if not old or not new or not confirm:
            QMessageBox.warning(self, '提示', '请填写所有密码字段！'); return
        if new != confirm:
            QMessageBox.warning(self, '提示', '两次输入的新密码不一致！'); return
        if len(new) < 4:
            QMessageBox.warning(self, '提示', '新密码长度不能少于4位！'); return

        try:
            row = db.execute_one("SELECT Password FROM UserAccount WHERE UserID=?", (self.user_id,))
            if not row or row[0] != db.hash_password(old):
                QMessageBox.warning(self, '错误', '当前密码不正确！'); return
            db.execute_non_query("UPDATE UserAccount SET Password=? WHERE UserID=?",
                                 (db.hash_password(new), self.user_id))
            QMessageBox.information(self, '成功', '密码修改成功！')
            self.old_pwd_input.clear()
            self.new_pwd_input.clear()
            self.confirm_pwd_input.clear()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def edit_security(self):
        try:
            row = db.execute_one(
                "SELECT SecurityQuestion, SecurityAnswer FROM UserAccount WHERE UserID=?",
                (self.user_id,)
            )
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e)); return

        cur_q = row[0] if row else ''
        cur_a = row[1] if row else ''

        dlg = SecurityEditDialog(self, user_id=self.user_id, current_question=cur_q, current_answer=cur_a)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        data, err = dlg.validate_and_get()
        if err:
            QMessageBox.warning(self, '提示', err); return
        try:
            db.execute_non_query(
                "UPDATE UserAccount SET SecurityQuestion=?, SecurityAnswer=? WHERE UserID=?",
                (data['question'], data['answer'], self.user_id)
            )
            self.load_security()
            QMessageBox.information(self, '成功', '密保设置已更新！')
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))