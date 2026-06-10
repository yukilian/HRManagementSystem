import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox, QDialog
from PyQt6.uic import loadUi

import db
import os
class LoginWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        #获取当前脚本所在文件夹路径
        base_path=os.path.dirname(os.path.abspath(__file__))
        ui_path=os.path.join(base_path,'..','ui','login.ui')
        loadUi(ui_path,self) # 将 UI 文件转换为代码中的窗口界面

        #绑定按钮
        self.login_btn.clicked.connect(self.handle_login)
        self.forget_pass_btn.clicked.connect(self.open_forget_password)
        #快捷方式-输入密码后回车就可以执行handle_login
        self.password_input.returnPressed.connect(self.handle_login)

    #登录逻辑
    def handle_login(self):
        username=self.username_input.text().strip()
        password=self.password_input.text().strip()

        if not username:
            QMessageBox.warning(self, '提示', '请输入账号！')
            self.username_input.setFocus()
            return
        if not password:
            QMessageBox.warning(self, '提示', '请输入密码！')
            self.password_input.setFocus()
            return

        #查询逻辑
        try:
            sql="""
                SELECT u.UserID,u.Username,u.Role,u.EmpID,
                        e.EmpName,d.ManagerID,e.DeptID
                FROM UserAccount u
                LEFT JOIN Employee e ON u.EmpID=e.EmpID
                LEFT JOIN Department d ON e.DeptID=d.DeptID
                WHERE u.Username=? AND u.Password=?
            """

            #执行查询
            user=db.execute_one(sql,(username,db.hash_password(password)))
        except ConnectionError as e:
            QMessageBox.critical(self, '数据库错误', str(e))  # 数据库连接报错处理
            return

        #user=None：账号密码不匹配
        if user is None:
            QMessageBox.warning(self, '登录失败', '账号或密码错误，请重试！')
            self.password_input.clear()
            self.password_input.setFocus()#光标移动到密码框
            return

        role = user[2]
        emp_id = user[3]
        emp_name = user[4] if user[4] else username
        manager_id = user[5]
        dept_id = user[6]

        is_dept_manager=(role=='普通职员')and(emp_id is not None)and(emp_id==manager_id)

        try:
            if role=='管理员':
                from windows.admin_window import AdminWindow
                self._next=AdminWindow(emp_name)
            elif is_dept_manager:
                from windows.manager_window import ManagerWindow
                self._next = ManagerWindow(emp_name, emp_id, dept_id)
            else:
                from windows.employee_window import EmployeeWindow
                self._next = EmployeeWindow(emp_name, emp_id)

            self._next.show()
            self.close()
        except Exception as e:
            # 捕获初始化过程中的任何异常（如 UI 控件缺失），并弹窗提示
            QMessageBox.critical(self, '界面加载失败', f'加载主界面时发生错误：\n{str(e)}')

    def open_forget_password(self):
        self._forget=ForgetPasswordWindow()
        self._forget.show()

class ForgetPasswordWindow(QDialog):
    def __init__(self):
        super().__init__()
        # 获取当前脚本所在文件夹路径
        base_path = os.path.dirname(os.path.abspath(__file__))
        ui_path = os.path.join(base_path, '..', 'ui', 'forget_password.ui')
        loadUi(ui_path, self)  # 将 UI 文件转换为代码中的窗口界面

        self.question_label.hide()
        self.answer_input.hide()
        self.submit_answer_btn.hide()
        self.result_label.hide()

        self.check_account_btn.clicked.connect(self.check_account)
        self.submit_answer_btn.clicked.connect(self.check_answer)
        self.back_btn.clicked.connect(self.close)

        self._correct_answer=None
        self._user_password=None

    def check_account(self):
        username = self.account_input.text().strip()
        if not username:
            QMessageBox.warning(self, '提示', '请输入账号！')
            return
        try:
            row = db.execute_one(
                "SELECT Password, SecurityQuestion, SecurityAnswer FROM UserAccount WHERE Username = ?",
                (username,)
            )
        except ConnectionError as e:
            QMessageBox.critical(self, '数据库错误', str(e))
            return

        if row is None:
            QMessageBox.warning(self, '账号不存在', f'账号 "{username}" 不存在！')
            return

        self._user_password = row[0]
        sec_question = row[1]
        self._correct_answer = row[2]

        if not sec_question or not self._correct_answer:
            QMessageBox.information(self, '提示', '该账号未设置密保问题，请联系管理员重置密码。')
            return

        self.question_label.setText(f'密保问题：{sec_question}')  # ✅ 修复拼写
        self.question_label.show()
        self.answer_input.clear()
        self.answer_input.show()
        self.submit_answer_btn.show()
        self.result_label.hide()
        self.account_input.setEnabled(False)
        self.check_account_btn.setEnabled(False)

    def check_answer(self):
        answer = self.answer_input.text().strip()
        if not answer:
            QMessageBox.warning(self, '提示', '请输入密保答案！')
            return

        if db.hash_password(answer) == self._correct_answer:
            # 重置密码为123456
            try:
                db.execute_non_query(
                    "UPDATE UserAccount SET Password=? WHERE Username=?",
                    (db.hash_password('123456'), self.account_input.text().strip())
                )
            except Exception as e:
                QMessageBox.critical(self, '错误', f'密码重置失败：{str(e)}')
                return

            self.result_label.setStyleSheet('color: green; font-weight: bold;')
            self.result_label.setText('答案正确！')
            self.result_label.show()
            QMessageBox.information(self, '找回成功',
                                    '验证成功！\n\n您的密码已重置为：123456\n请登录后尽快修改密码。')
        else:
            self.result_label.setStyleSheet('color: red; font-weight: bold;')
            self.result_label.setText('回答错误，请重试！')
            self.result_label.show()
            self.answer_input.clear()
            self.answer_input.setFocus()



if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = LoginWindow()
    w.show()
    sys.exit(app.exec())#启动-关机