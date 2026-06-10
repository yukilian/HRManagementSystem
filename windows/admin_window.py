import sys

from PyQt6.QtWidgets import (
    QMainWindow, QDialog, QMessageBox, QTableWidgetItem,
    QPushButton, QLabel, QLineEdit, QComboBox,
    QVBoxLayout, QHBoxLayout, QWidget, QDialogButtonBox,
    QFormLayout, QApplication, QHeaderView
)
from PyQt6.QtCore import Qt
from PyQt6.uic import loadUi
import db

import os


# ── 工具函数 ──────────────────────────────────────────────
def set_table_row(table, row, values):
    """向 QTableWidget 某行填充数据（纯文本）"""
    for col, val in enumerate(values):
        item = QTableWidgetItem(str(val) if val is not None else '')
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        table.setItem(row, col, item)


def add_action_buttons(table, row, labels_slots):
    """
    在表格最后一列放若干操作按钮。
    labels_slots: [('按钮文字', callback), ...]
    callback 会接收 row 作为参数。
    """
    cell_widget = QWidget()
    layout = QHBoxLayout(cell_widget)
    layout.setContentsMargins(2, 2, 2, 2)
    layout.setSpacing(4)
    for label, slot in labels_slots:
        btn = QPushButton(label)
        btn.setFixedHeight(24)
        btn.clicked.connect(slot)
        layout.addWidget(btn)
    table.setCellWidget(row, table.columnCount() - 1, cell_widget)


# ── 弹窗：新增/编辑部门 ───────────────────────────────────
class DeptDialog(QDialog):
    def __init__(self, parent=None, dept_id=None, dept_name='', dept_address='', dept_phone=''):
        super().__init__(parent)
        self.dept_id = dept_id
        self.setWindowTitle('编辑部门' if dept_id else '新增部门')
        self.setFixedSize(340, 200)

        form = QFormLayout()
        self.name_input    = QLineEdit(dept_name)
        self.address_input = QLineEdit(dept_address)
        self.phone_input   = QLineEdit(dept_phone)
        form.addRow('部门名称 *', self.name_input)
        form.addRow('部门地址',   self.address_input)
        form.addRow('部门电话',   self.phone_input)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    def get_data(self):
        return {
            'name':    self.name_input.text().strip(),
            'address': self.address_input.text().strip(),
            'phone':   self.phone_input.text().strip(),
        }


# ── 弹窗：编辑职员（调岗） ────────────────────────────────
class EmpEditDialog(QDialog):
    def __init__(self, parent=None, emp_id=None, emp_name='', current_dept_id=None):
        super().__init__(parent)
        self.emp_id = emp_id
        self.setWindowTitle(f'编辑职员：{emp_name}')
        self.setFixedSize(300, 140)

        self.dept_combo = QComboBox()
        self._dept_map = {}   # {显示名: DeptID}
        try:
            rows = db.execute_query("SELECT DeptID, DeptName FROM Department ORDER BY DeptID")
            for r in rows:
                self.dept_combo.addItem(r[1], r[0])
                self._dept_map[r[1]] = r[0]
            # 定位到当前部门
            for i in range(self.dept_combo.count()):
                if self.dept_combo.itemData(i) == current_dept_id:
                    self.dept_combo.setCurrentIndex(i)
                    break
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e))

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('更改所属部门：'))
        layout.addWidget(self.dept_combo)
        layout.addWidget(btns)

    def get_dept_id(self):
        return self.dept_combo.currentData()


# ── 弹窗：新增职员 ────────────────────────────────────────
class EmpAddDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('新增职员')
        self.setFixedSize(380, 400)

        form = QFormLayout()
        self.empid_input    = QLineEdit()
        self.name_input     = QLineEdit()
        self.gender_combo   = QComboBox()
        self.gender_combo.addItems(['男', '女'])
        self.birth_input    = QLineEdit(); self.birth_input.setPlaceholderText('YYYY-MM-DD')
        self.dept_combo     = QComboBox()
        self.phone_input    = QLineEdit()
        self.address_input  = QLineEdit()
        self.position_input = QLineEdit()
        self.hire_input     = QLineEdit(); self.hire_input.setPlaceholderText('YYYY-MM-DD（留空为今日）')

        form.addRow('职员编号 *', self.empid_input)
        form.addRow('姓名 *',     self.name_input)
        form.addRow('性别',       self.gender_combo)
        form.addRow('出生日期',   self.birth_input)
        form.addRow('部门 *',     self.dept_combo)
        form.addRow('电话',       self.phone_input)
        form.addRow('地址',       self.address_input)
        form.addRow('职位',       self.position_input)
        form.addRow('入职日期',   self.hire_input)

        try:
            rows = db.execute_query("SELECT DeptID, DeptName FROM Department ORDER BY DeptID")
            for r in rows:
                self.dept_combo.addItem(r[1], r[0])
        except ConnectionError:
            pass

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    def get_data(self):
        hire = self.hire_input.text().strip() or None
        birth = self.birth_input.text().strip() or None
        return {
            'emp_id':   self.empid_input.text().strip(),
            'name':     self.name_input.text().strip(),
            'gender':   self.gender_combo.currentText(),
            'birth':    birth,
            'dept_id':  self.dept_combo.currentData(),
            'phone':    self.phone_input.text().strip(),
            'address':  self.address_input.text().strip(),
            'position': self.position_input.text().strip(),
            'hire':     hire,
        }


# ── 弹窗：工资录入/编辑 ───────────────────────────────────
class SalaryEditDialog(QDialog):
    def __init__(self, parent=None, emp_id=None, emp_name='', salary_data=None):
        """
        salary_data: dict with keys matching Salary columns, or None for new record
        """
        super().__init__(parent)
        self.emp_id = emp_id
        self.salary_id = salary_data.get('SalaryID') if salary_data else None
        self.setWindowTitle(f'工资录入：{emp_name}')
        self.setFixedSize(360, 440)

        def make_field(val=0):
            le = QLineEdit(str(val) if val else '0')
            return le

        sd = salary_data or {}
        form = QFormLayout()
        self.month_input    = QLineEdit(str(sd.get('SalaryMonth', '')))
        self.month_input.setPlaceholderText('如：202605')
        self.base_input     = make_field(sd.get('BaseSalary', 0))
        self.allow_input    = make_field(sd.get('Allowance', 0))
        self.tax_input      = make_field(sd.get('Tax', 0))
        self.ins_input      = make_field(sd.get('Insurance', 0))
        self.fund_input     = make_field(sd.get('HousingFund', 0))
        self.water_input    = make_field(sd.get('WaterFee', 0))
        self.gas_input      = make_field(sd.get('GasFee', 0))
        self.rent_input     = make_field(sd.get('RentFee', 0))
        self.union_input    = make_field(sd.get('UnionFee', 0))
        self.net_label      = QLabel('自动计算')

        form.addRow('月份 *',     self.month_input)
        form.addRow('基本工资',   self.base_input)
        form.addRow('津贴',       self.allow_input)
        form.addRow('税费',       self.tax_input)
        form.addRow('保险',       self.ins_input)
        form.addRow('公积金',     self.fund_input)
        form.addRow('水费',       self.water_input)
        form.addRow('煤气费',     self.gas_input)
        form.addRow('房租',       self.rent_input)
        form.addRow('会费',       self.union_input)
        form.addRow('实发工资',   self.net_label)

        # 实时计算实发工资
        for field in [self.base_input, self.allow_input, self.tax_input,
                      self.ins_input, self.fund_input, self.water_input,
                      self.gas_input, self.rent_input, self.union_input]:
            field.textChanged.connect(self._update_net)
        self._update_net()

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    def _update_net(self):
        def f(le):
            try: return float(le.text())
            except: return 0.0
        net = (f(self.base_input) + f(self.allow_input)
               - f(self.tax_input) - f(self.ins_input) - f(self.fund_input)
               - f(self.water_input) - f(self.gas_input)
               - f(self.rent_input) - f(self.union_input))
        self.net_label.setText(f'<b>{net:.2f}</b> 元')

    def get_data(self):
        def f(le):
            try: return float(le.text())
            except: return 0.0
        return {
            'month':    self.month_input.text().strip(),
            'base':     f(self.base_input),
            'allow':    f(self.allow_input),
            'tax':      f(self.tax_input),
            'ins':      f(self.ins_input),
            'fund':     f(self.fund_input),
            'water':    f(self.water_input),
            'gas':      f(self.gas_input),
            'rent':     f(self.rent_input),
            'union':    f(self.union_input),
        }


# ── 弹窗：考勤审核 ────────────────────────────────────────
class AttReviewDialog(QDialog):
    def __init__(self, parent=None, att_id=None, emp_name='', work_date='', att_type='', reason=''):
        super().__init__(parent)
        self.att_id = att_id
        self.setWindowTitle('考勤审核')
        self.setFixedSize(320, 220)

        self.status_combo = QComboBox()
        self.status_combo.addItems(['待审核', '已通过', '已驳回'])

        form = QFormLayout()
        form.addRow('职员', QLabel(emp_name))
        form.addRow('日期', QLabel(str(work_date)))
        form.addRow('类型', QLabel(att_type))
        form.addRow('事由', QLabel(reason or '无'))
        form.addRow('审核结果', self.status_combo)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    def get_status(self):
        return self.status_combo.currentText()


# ── 弹窗：新增考勤记录 ────────────────────────────────────
class AttAddDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('新增考勤记录')
        self.setFixedSize(360, 300)

        self.emp_combo   = QComboBox()
        self.date_input  = QLineEdit(); self.date_input.setPlaceholderText('YYYY-MM-DD')
        self.type_combo  = QComboBox(); self.type_combo.addItems(['正常', '加班', '请假', '休假'])
        self.in_input    = QLineEdit(); self.in_input.setPlaceholderText('HH:MM:SS')
        self.out_input   = QLineEdit(); self.out_input.setPlaceholderText('HH:MM:SS')
        self.reason_input = QLineEdit()

        #下拉框-选择职员
        try:
            rows = db.execute_query("SELECT EmpID, EmpName FROM Employee ORDER BY EmpID")
            for r in rows:
                self.emp_combo.addItem(f'{r[0]} - {r[1]}', r[0])
        except ConnectionError:
            pass

        form = QFormLayout()
        form.addRow('职员 *',   self.emp_combo)
        form.addRow('日期 *',   self.date_input)
        form.addRow('类型 *',   self.type_combo)
        form.addRow('签到时间', self.in_input)
        form.addRow('签退时间', self.out_input)
        form.addRow('事由',     self.reason_input)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.button(QDialogButtonBox.StandardButton.Ok).setText("确认")
        btns.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")

        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(btns)

    #返回字典
    def get_data(self):
        return {
            'emp_id': self.emp_combo.currentData(),
            'date':   self.date_input.text().strip(),
            'type':   self.type_combo.currentText(),
            'in':     self.in_input.text().strip() or None,
            'out':    self.out_input.text().strip() or None,
            'reason': self.reason_input.text().strip() or None,
        }


# ── 管理员主窗口 ──────────────────────────────────────────
class AdminWindow(QMainWindow):
    def __init__(self, emp_name):
        super().__init__()
        base_path = os.path.dirname(os.path.abspath(__file__))
        ui_path = os.path.join(base_path, '..', 'ui', 'admin_window.ui')
        loadUi(ui_path, self)  # 将 UI 文件转换为代码中的窗口界面

        # 1. 将垂直表头的调整模式改为“固定(Fixed)”

        self.emp_table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Fixed)

        # 2. 设置默认行高为 60 像素
        self.emp_table.verticalHeader().setDefaultSectionSize(60)
        # 导航按钮切换页面
        self.btn_dept.clicked.connect(lambda: self._switch_page(0))
        self.btn_emp.clicked.connect(lambda: self._switch_page(1))
        self.btn_salary.clicked.connect(lambda: self._switch_page(2))
        self.btn_attendance.clicked.connect(lambda: self._switch_page(3))
        self.btn_logout.clicked.connect(self.handle_logout)

        # 部门管理
        self.btn_add_dept.clicked.connect(self.add_dept)
        # 职员管理
        self.btn_emp_search.clicked.connect(self.search_emp)
        self.btn_emp_reset.clicked.connect(self.load_emp)
        self.btn_add_emp.clicked.connect(self.add_emp)
        # 工资录入
        self.btn_salary_search.clicked.connect(self.search_salary)
        self.btn_add_salary.clicked.connect(self.add_salary)
        # 考勤管理
        self.btn_att_search.clicked.connect(self.search_att)
        self.btn_add_att.clicked.connect(self.add_att)
        self.att_status_filter.currentIndexChanged.connect(self.load_att)

        # 初始加载数据
        self.load_dept()
        self.load_emp()
        self.load_salary()
        self.load_att()

    def _switch_page(self, index):
        self.stackedWidget.setCurrentIndex(index)

    # ── 退出登录 ──
    def handle_logout(self):
        reply = QMessageBox.question(self, '退出', '确定要退出登录吗？',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            from windows.login_window import LoginWindow
            self._login = LoginWindow()
            self._login.show()
            self.close()

    # ══════════════════════════════════════════════════════
    # 部门管理
    # ══════════════════════════════════════════════════════
    def load_dept(self):
        try:
            rows = db.execute_query("""
                SELECT d.DeptID, d.DeptName, d.DeptAddress, d.DeptPhone,
                       COUNT(e.EmpID) AS EmpCount
                FROM Department d
                LEFT JOIN Employee e ON d.DeptID = e.DeptID
                GROUP BY d.DeptID, d.DeptName, d.DeptAddress, d.DeptPhone
                ORDER BY d.DeptID
            """)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        t = self.dept_table

        # 1. 动态将表格设为 5 列，并设置列标题（避免 UI 文件限制）
        t.setColumnCount(5)
        t.setHorizontalHeaderLabels(['部门名称', '部门地址', '部门电话', '人数', '操作'])

        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            dept_id, name, addr, phone, count = r[0], r[1], r[2], r[3], r[4]
            set_table_row(t, i, [name, addr, phone,count])
            add_action_buttons(t, i, [
                ('编辑', lambda _, did=dept_id, n=name, a=addr, p=phone: self.edit_dept(did, n, a, p)),
                ('删除', lambda _, did=dept_id, n=name: self.delete_dept(did, n)),
            ])
        t.resizeColumnsToContents()

    def add_dept(self):
        dlg = DeptDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:#打开弹窗并等待
            return
        d = dlg.get_data()
        if not d['name']:
            QMessageBox.warning(self, '提示', '部门名称不能为空！'); return
        try:
            db.execute_non_query(
                "INSERT INTO Department (DeptName, DeptAddress, DeptPhone) VALUES (?, ?, ?)",
                (d['name'], d['address'], d['phone'])
            )
            self.load_dept()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def edit_dept(self, dept_id, name, addr, phone):
        dlg = DeptDialog(self, dept_id=dept_id, dept_name=name, dept_address=addr, dept_phone=phone)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg.get_data()
        if not d['name']:
            QMessageBox.warning(self, '提示', '部门名称不能为空！'); return
        try:
            db.execute_non_query(
                "UPDATE Department SET DeptName=?, DeptAddress=?, DeptPhone=? WHERE DeptID=?",
                (d['name'], d['address'], d['phone'], dept_id)
            )
            self.load_dept()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def delete_dept(self, dept_id, name):
        reply = QMessageBox.question(
            self, '确认删除', f'确定要删除部门「{name}」吗？\n该部门下的职员部门信息将被清空。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            db.execute_non_query("UPDATE Employee SET DeptID=NULL WHERE DeptID=?", (dept_id,))
            #把Employee表里面在DeptID部门下的职员部门进行NULL处理
            db.execute_non_query("DELETE FROM Department WHERE DeptID=?", (dept_id,))
            self.load_dept()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    # ══════════════════════════════════════════════════════
    # 职员管理
    # ══════════════════════════════════════════════════════
    # 匹配关键词搜索
    def _fetch_emp(self, keyword=''):
        sql = """
            SELECT e.EmpID, e.EmpName, e.Gender, d.DeptName, e.DeptID
            FROM Employee e
            LEFT JOIN Department d ON e.DeptID = d.DeptID
            WHERE e.EmpName LIKE ?
            ORDER BY e.EmpID
        """
        return db.execute_query(sql, (f'%{keyword}%',))

    #获得搜索结果
    def load_emp(self):
        try:
            rows = self._fetch_emp()#传入空字符串‘%%’可以匹配任意长度的字符串
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_emp_table(rows)

    def search_emp(self):
        kw = self.emp_search_input.text().strip()
        try:
            rows = self._fetch_emp(kw)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_emp_table(rows)

    #表格展示
    def _render_emp_table(self, rows):
        t = self.emp_table
        t.setColumnCount(5)
        t.setHorizontalHeaderLabels(['职员编号', '姓名', '性别', '所属部门', '操作'])
        t.setRowCount(len(rows))
        for i, r in enumerate(rows):
            emp_id, name, gender, dept_name, dept_id = r[0], r[1], r[2], r[3], r[4]
            set_table_row(t, i, [emp_id, name, gender or '', dept_name or ''])
            add_action_buttons(t, i, [
                ('编辑', lambda _, eid=emp_id, en=name, did=dept_id: self.edit_emp(eid, en, did)),
                ('删除', lambda _, eid=emp_id, en=name: self.delete_emp(eid, en)),
            ])
        t.resizeColumnsToContents()

    def add_emp(self):
        dlg = EmpAddDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg.get_data()
        if not d['emp_id'] or not d['name'] or not d['dept_id']:
            QMessageBox.warning(self, '提示', '职员编号、姓名、部门为必填项！'); return
        try:
            sql = """INSERT INTO Employee
                     (EmpID, EmpName, Gender, BirthDate, DeptID, Phone, Address, Position, HireDate)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"""
            db.execute_non_query(sql, (
                d['emp_id'], d['name'], d['gender'], d['birth'],
                d['dept_id'], d['phone'], d['address'], d['position'], d['hire']
            ))
            self.load_emp()
            self.load_dept()   # 刷新部门人数
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    #编辑-只能修改部门
    def edit_emp(self, emp_id, emp_name, dept_id):
        dlg = EmpEditDialog(self, emp_id=emp_id, emp_name=emp_name, current_dept_id=dept_id)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_dept = dlg.get_dept_id()
        try:
            db.execute_non_query("UPDATE Employee SET DeptID=? WHERE EmpID=?", (new_dept, emp_id))
            #职员管理，部门管理都更新
            self.load_emp()
            self.load_dept()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def delete_emp(self, emp_id, emp_name):
        reply = QMessageBox.question(
            self, '确认删除', f'确定要删除职员「{emp_name}」吗？\n相关工资和考勤记录也将一并删除。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            db.execute_non_query("DELETE FROM Attendance WHERE EmpID=?", (emp_id,))
            db.execute_non_query("DELETE FROM Salary WHERE EmpID=?", (emp_id,))
            db.execute_non_query("DELETE FROM UserAccount WHERE EmpID=?", (emp_id,))
            db.execute_non_query("DELETE FROM Employee WHERE EmpID=?", (emp_id,))
            self.load_emp()
            self.load_dept()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    # ══════════════════════════════════════════════════════
    # 工资录入
    # ══════════════════════════════════════════════════════
    def _fetch_salary(self, keyword='', month=''):
        sql = """
            SELECT s.SalaryID, e.EmpID, e.EmpName, d.DeptName,
                   s.SalaryMonth,
                   (s.BaseSalary + s.Allowance - s.Tax - s.Insurance - s.HousingFund
                    - s.WaterFee - s.GasFee - s.RentFee - s.UnionFee) AS NetSalary
            FROM Salary s
            JOIN Employee e ON s.EmpID = e.EmpID
            LEFT JOIN Department d ON e.DeptID = d.DeptID
            WHERE e.EmpName LIKE ?
              AND (? = '' OR CAST(s.SalaryMonth AS NVARCHAR) LIKE ?)
            ORDER BY s.SalaryMonth DESC, e.EmpID
        """
        return db.execute_query(sql, (f'%{keyword}%', month, f'%{month}%'))

    #加载
    def load_salary(self):
        try:
            rows = self._fetch_salary()
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_salary_table(rows)

    def search_salary(self):
        kw    = self.salary_search_input.text().strip()
        month = self.salary_month_input.text().strip()
        try:
            rows = self._fetch_salary(kw, month)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_salary_table(rows)

    #画表
    def _render_salary_table(self, rows):
        t = self.salary_table
        t.setRowCount(len(rows))

        t.setColumnCount(6)
        t.setHorizontalHeaderLabels(['职员编号', '姓名', '所属部门', '发放月份','工资总额', '操作'])

        for i, r in enumerate(rows):
            sal_id, emp_id, name, dept, month, net = r
            set_table_row(t, i, [emp_id, name, dept or '', month, f'{net:.2f}' if net else '0.00'])
            add_action_buttons(t, i, [
                ('编辑', lambda _, sid=sal_id, en=name, eid=emp_id: self.edit_salary(sid, eid, en)),
                ('删除', lambda _, sid=sal_id: self.delete_salary(sid)),
            ])
        t.resizeColumnsToContents()

    def add_salary(self):
        # 先选职员
        try:
            emps = db.execute_query("SELECT EmpID, EmpName FROM Employee ORDER BY EmpID")
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        dlg = SalaryEditDialog(self, emp_name='（新增）')
        # 让用户先选职员
        emp_combo = QComboBox()
        for r in emps:
            emp_combo.addItem(f'{r[0]} - {r[1]}', r[0])

        inner = QDialog(self)
        inner.setWindowTitle('选择职员')
        inner.setFixedSize(280, 100)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(inner.accept)
        btns.rejected.connect(inner.reject)
        lay = QVBoxLayout(inner)
        lay.addWidget(QLabel('请选择职员：'))
        lay.addWidget(emp_combo)
        lay.addWidget(btns)
        if inner.exec() != QDialog.DialogCode.Accepted:
            return

        emp_id   = emp_combo.currentData()
        emp_name = emp_combo.currentText()
        dlg2 = SalaryEditDialog(self, emp_id=emp_id, emp_name=emp_name)
        if dlg2.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg2.get_data()
        if not d['month']:
            QMessageBox.warning(self, '提示', '月份不能为空！'); return
        try:
            sql = """INSERT INTO Salary
                     (EmpID, BaseSalary, Allowance, Tax, Insurance, HousingFund,
                      WaterFee, GasFee, RentFee, UnionFee, SalaryMonth)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"""
            db.execute_non_query(sql, (
                emp_id, d['base'], d['allow'], d['tax'], d['ins'], d['fund'],
                d['water'], d['gas'], d['rent'], d['union'], d['month']
            ))
            self.load_salary()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def edit_salary(self, salary_id, emp_id, emp_name):
        try:
            row = db.execute_one(
                "SELECT SalaryID, EmpID, BaseSalary, Allowance, Tax, Insurance, "
                "HousingFund, WaterFee, GasFee, RentFee, UnionFee, SalaryMonth "
                "FROM Salary WHERE SalaryID=?", (salary_id,)
            )
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return

        if not row:
            return

        sal_data = {
            'SalaryID': row[0], 'BaseSalary': row[2], 'Allowance': row[3],
            'Tax': row[4], 'Insurance': row[5], 'HousingFund': row[6],
            'WaterFee': row[7], 'GasFee': row[8], 'RentFee': row[9],
            'UnionFee': row[10], 'SalaryMonth': row[11]
        }
        dlg = SalaryEditDialog(self, emp_id=emp_id, emp_name=emp_name, salary_data=sal_data)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg.get_data()
        try:
            sql = """UPDATE Salary SET BaseSalary=?, Allowance=?, Tax=?, Insurance=?,
                     HousingFund=?, WaterFee=?, GasFee=?, RentFee=?, UnionFee=?, SalaryMonth=?
                     WHERE SalaryID=?"""
            db.execute_non_query(sql, (
                d['base'], d['allow'], d['tax'], d['ins'], d['fund'],
                d['water'], d['gas'], d['rent'], d['union'], d['month'], salary_id
            ))
            self.load_salary()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def delete_salary(self, salary_id):
        reply = QMessageBox.question(self, '确认删除', '确定要删除这条工资记录吗？',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            db.execute_non_query("DELETE FROM Salary WHERE SalaryID=?", (salary_id,))
            self.load_salary()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    # ══════════════════════════════════════════════════════
    # 考勤管理
    # ══════════════════════════════════════════════════════
    #数据筛选
    def _fetch_att(self, keyword='', status_filter='全部状态'):
        status_clause = "" if status_filter == '全部状态' else "AND a.Status = ?"
        sql = f"""
            SELECT a.AttendanceID , e.EmpID, e.EmpName, d.DeptName,
                   a.WorkDate, a.Type, a.Reason, a.Status
            FROM Attendance a
            JOIN Employee e ON a.EmpID = e.EmpID
            LEFT JOIN Department d ON e.DeptID = d.DeptID
            WHERE e.EmpName LIKE ?
            {status_clause}
            ORDER BY a.WorkDate DESC
        """
        params = [f'%{keyword}%']
        if status_filter != '全部状态':
            params.append(status_filter)
        return db.execute_query(sql, params)

    #加载数据
    def load_att(self):
        kw     = self.att_search_input.text().strip()
        status = self.att_status_filter.currentText()
        try:
            rows = self._fetch_att(kw, status)
        except ConnectionError as e:
            QMessageBox.critical(self, '错误', str(e)); return
        self._render_att_table(rows)

    def search_att(self):
        self.load_att()

    def _render_att_table(self, rows):
        t = self.att_table
        t.setRowCount(len(rows))

        t.setColumnCount(8)
        t.setHorizontalHeaderLabels(['职员编号', '姓名', '所属部门', '日期', '事由', '考勤类型','审核状态','操作'])

        for i, r in enumerate(rows):
            #r里面的值分别赋到里面去
            att_id, emp_id, name, dept, date, att_type, reason, status = r
            set_table_row(t, i, [emp_id, name, dept or '', str(date), att_type, reason or '', status or '待审核'])
            add_action_buttons(t, i, [
                ('审核', lambda _, aid=att_id, en=name, d=date, tp=att_type, rs=reason:
                 self.review_att(aid, en, d, tp, rs)),
                ('删除', lambda _, aid=att_id: self.delete_att(aid)),
            ])
        t.resizeColumnsToContents()

    #审核弹窗
    def review_att(self, att_id, emp_name, work_date, att_type, reason):
        dlg = AttReviewDialog(self, att_id=att_id, emp_name=emp_name,
                              work_date=work_date, att_type=att_type, reason=reason)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        new_status = dlg.get_status()
        try:
            db.execute_non_query("UPDATE Attendance SET Status=? WHERE AttendanceID =?",
                                 (new_status, att_id))
            self.load_att()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def add_att(self):
        dlg = AttAddDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        d = dlg.get_data()
        if not d['emp_id'] or not d['date']:
            QMessageBox.warning(self, '提示', '职员和日期为必填项！'); return

        # 计算时长
        duration = None
        if d['in'] and d['out']:
            try:
                from datetime import datetime
                fmt = '%H:%M:%S'
                t1 = datetime.strptime(d['in'], fmt)
                t2 = datetime.strptime(d['out'], fmt)
                duration = (t2 - t1).seconds / 3600
            except Exception:
                pass

        try:
            sql = """INSERT INTO Attendance
                     (EmpID, WorkDate, Type, CheckInTime, CheckOutTime, Duration, Reason, Status)
                     VALUES (?, ?, ?, ?, ?, ?, ?, '待审核')"""
            db.execute_non_query(sql, (
                d['emp_id'], d['date'], d['type'], d['in'], d['out'], duration, d['reason']
            ))
            self.load_att()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

    def delete_att(self, att_id):
        reply = QMessageBox.question(self, '确认删除', '确定要删除这条考勤记录吗？',
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            db.execute_non_query("DELETE FROM Attendance WHERE AttendanceID =?", (att_id,))
            self.load_att()
        except Exception as e:
            QMessageBox.critical(self, '错误', str(e))

if __name__ == '__main__':
    # 模拟启动，传递一个管理员名字测试
    app = QApplication(sys.argv)
    # 这里的 emp_name 只是为了测试初始化
    window = AdminWindow(emp_name='管理员测试')
    window.show()
    sys.exit(app.exec())