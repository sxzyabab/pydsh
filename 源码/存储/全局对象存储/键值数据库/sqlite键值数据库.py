'SQLite 上的键值对象库：一个连接一张表，值存 BLOB'
import os,sqlite3,threading,time
from ..协议 import 对象存储
from ..异常 import 对象不存在错误
__all__=['sqlite键值数据库']

class sqlite键值数据库(对象存储):
    '键到字节的映射。写入覆盖同键旧值，不保留历史'
    def __init__(自身,路径:str):
        自身.路径=路径 if 路径==':memory:' else os.path.abspath(路径)
        if 自身.路径!=':memory:':
            os.makedirs(os.path.dirname(自身.路径) or '.',exist_ok=True)
        #check_same_thread=False 让连接能跨线程用，并发保护交给下面这把锁
        自身._连接=sqlite3.connect(自身.路径,check_same_thread=False)
        自身._锁=threading.Lock()
        with 自身._锁:
            自身._连接.execute('''
                CREATE TABLE IF NOT EXISTS 键值 (
                    键     TEXT PRIMARY KEY,
                    字节数 INTEGER NOT NULL,
                    更新时间 REAL NOT NULL,
                    数据   BLOB NOT NULL
                ) STRICT
            ''')
            自身._连接.commit()

    def 读取(自身,键:str)->bytes:
        '整份读进内存。缺键抛 对象不存在错误，它同时是 KeyError'
        with 自身._锁:
            行=自身._连接.execute('SELECT 数据 FROM 键值 WHERE 键 = ?',(键,)).fetchone()
        if 行 is None:
            raise 对象不存在错误(f'没有键为 {键!r} 的记录')
        return 行[0]

    def 写入(自身,键:str,字节):
        '覆盖同键旧值。字节数与更新时间跟着一起换'
        with 自身._锁:
            自身._连接.execute(
                'INSERT INTO 键值 (键,字节数,更新时间,数据) VALUES (?,?,?,?) '
                'ON CONFLICT(键) DO UPDATE SET 字节数=excluded.字节数,'
                '更新时间=excluded.更新时间,数据=excluded.数据',
                (键,len(字节),time.time(),字节),
            )
            自身._连接.commit()

    def 存在(自身,键:str)->bool:
        '只查有没有这一行，不读值'
        with 自身._锁:
            行=自身._连接.execute('SELECT 1 FROM 键值 WHERE 键 = ?',(键,)).fetchone()
        return 行 is not None

    def 删除(自身,键:str)->bool:
        '返回删除前是否存在'
        with 自身._锁:
            游标=自身._连接.execute('DELETE FROM 键值 WHERE 键 = ?',(键,))
            自身._连接.commit()
            return 游标.rowcount>0

    def 元数据(自身,键:str)->dict:
        '只读三列，不碰数据列。缺键抛 对象不存在错误'
        with 自身._锁:
            行=自身._连接.execute('SELECT 键,字节数,更新时间 FROM 键值 WHERE 键 = ?',(键,)).fetchone()
        if 行 is None:
            raise 对象不存在错误(f'没有键为 {键!r} 的记录')
        return {'键':行[0],'字节数':行[1],'更新时间':行[2]}

    @property
    def 总字节数(自身)->int:
        '走整数列求和，不碰数据列。空表得 0'
        with 自身._锁:
            return 自身._连接.execute('SELECT coalesce(sum(字节数),0) FROM 键值').fetchone()[0]

    @property
    def 总文件数(自身)->int:
        '行数'
        with 自身._锁:
            return 自身._连接.execute('SELECT count(*) FROM 键值').fetchone()[0]

    def 文件清单(自身):
        '交出全部键。先在锁内取完再 yield，不让游标活到锁外'
        with 自身._锁:
            键列表=[行[0] for 行 in 自身._连接.execute('SELECT 键 FROM 键值')]
        yield from 键列表
