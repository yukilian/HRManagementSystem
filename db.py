import pyodbc
import hashlib
#连接数据库
SERVER='LYJ'
DATABASE='HRSystem'
CONNECTION_STRING=(
     f"DRIVER={{ODBC Driver 17 for SQL Server}};"
     f"SERVER={SERVER};"
     f"DATABASE={DATABASE};"
     f"Trusted_Connection=yes;"
)

#获取数据库连接
def get_connection():
    try:
        conn=pyodbc.connect(CONNECTION_STRING)
        return conn
    except pyodbc.Error as e:
        raise ConnectionError(f"数据库连接失败：{e}")

#执行查询语句，返回所有结果行
def execute_query(sql,params=None):
    #sql-查询语句；params-参数元组
    with get_connection()as conn:
        cursor=conn.cursor()#光标
        if params:
            cursor.execute(sql,params)
        else:
            cursor.execute(sql)
        return cursor.fetchall()

#查询返回第一行
def execute_one(sql,params=None):
    with get_connection() as conn:
        cursor=conn.cursor()
        if params:
            cursor.execute(sql,params)
        else:
            cursor.execute(sql)
        return cursor.fetchone()

#增删改语句
def execute_non_query(sql,params=None):
    with get_connection() as conn:
        cursor=conn.cursor()
        if params:
            cursor.execute(sql, params)
        else:
            cursor.execute(sql)
        conn.commit()
        return cursor.rowcount#返回受影响行数

#测试数据库连接是否正常
def test_connection():
    try:
        conn=get_connection()
        conn.close()
        print("数据库连接成功！")
        return True
    except ConnectionError as e:
        print(f"数据库连接失败")
        return False

#加密工具函数
def hash_password(password:str)->str:
#对密码进行SHA-256加密，返回64位十六进制字符串
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

if __name__ == '__main__':
    test_connection()