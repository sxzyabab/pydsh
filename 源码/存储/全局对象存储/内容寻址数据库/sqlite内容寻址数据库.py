'SQLite 上的内容寻址对象库：一张表存标识、长度、时间与字节'
import hashlib,io,os,sqlite3,threading,time
from ..协议 import 内容寻址存储库
from ..异常 import 对象不存在错误,数据格式错误,标识格式错误
__all__=['sqlite内容寻址对象库']

class sqlite内容寻址对象库(内容寻址存储库):
    '标识由字节算出。同一份字节只存一行，重复写入不刷新时间'
    def __init__(自身,路径:str):
        自身.路径=路径 if 路径==':memory:' else os.path.abspath(路径)
        if 自身.路径!=':memory:':
            os.makedirs(os.path.dirname(自身.路径) or '.',exist_ok=True)
        #check_same_thread=False 让连接能跨线程用，并发保护交给下面这把锁
        自身._连接=sqlite3.connect(自身.路径,check_same_thread=False)
        自身._锁=threading.Lock()
        with 自身._锁:
            自身._连接.execute('PRAGMA journal_mode = WAL')
            自身._连接.execute('''
                CREATE TABLE IF NOT EXISTS 对象 (
                    标识     TEXT PRIMARY KEY,
                    字节数   INTEGER NOT NULL,
                    修改时间 REAL NOT NULL,
                    数据     BLOB NOT NULL
                ) STRICT
            ''')
            自身._连接.commit()

    def _标识(自身,哈希:str)->str:
        '转小写与形态校验都只在这里。库里存的永远是纯小写，大写入参先归一化再查'
        if not isinstance(哈希,str):
            raise 标识格式错误(f'标识必须是 64 位十六进制字符串，实际是 {type(哈希).__name__}')
        哈希=哈希.lower()#调用方给大写也认
        if len(哈希)!=64 or 哈希.strip('0123456789abcdef'):
            raise 标识格式错误(f'标识必须是 64 位十六进制字符串（a-f 不区分大小写），实际是 {哈希!r}')
        return 哈希

    def 写入(自身,字节)->str:
        'INSERT OR IGNORE 就是同一份字节只存一次：主键已存在就跳过，不刷新修改时间'
        try:
            标识=hashlib.sha256(字节).hexdigest()
        except TypeError as 错误:
            #以 hashlib 为准：它接受任何支持缓冲协议的对象，这里只补消息不自定白名单
            raise 数据格式错误(
                f'要写入的数据必须支持缓冲协议（bytes、bytearray、memoryview 等），'
                f'实际是 {type(字节).__name__}',
            ) from 错误
        with 自身._锁:
            自身._连接.execute(
                'INSERT OR IGNORE INTO 对象 (标识,字节数,修改时间,数据) VALUES (?,?,?,?)',
                (标识,len(字节),time.time(),字节),
            )
            自身._连接.commit()
        return 标识

    def 读取(自身,哈希:str)->bytes:
        '整份读进内存。缺对象抛 对象不存在错误，它同时是 KeyError'
        with 自身._锁:
            行=自身._连接.execute('SELECT 数据 FROM 对象 WHERE 标识 = ?',(自身._标识(哈希),)).fetchone()
        if 行 is None:
            raise 对象不存在错误(f'没有标识为 {哈希} 的对象')
        return 行[0]

    def 打开(自身,哈希:str):
        'SQLite 给不出真文件句柄，只能交出全量内存流'
        return io.BytesIO(自身.读取(哈希))

    def 存在(自身,哈希:str)->bool:
        '只查有没有这一行，不读值'
        with 自身._锁:
            行=自身._连接.execute('SELECT 1 FROM 对象 WHERE 标识 = ?',(自身._标识(哈希),)).fetchone()
        return 行 is not None

    def 删除(自身,哈希:str)->bool:
        '返回删除前是否存在'
        with 自身._锁:
            游标=自身._连接.execute('DELETE FROM 对象 WHERE 标识 = ?',(自身._标识(哈希),))
            自身._连接.commit()
            return 游标.rowcount>0

    def 元数据(自身,哈希:str)->dict:
        '只读三列，不碰数据列。缺对象抛 对象不存在错误'
        with 自身._锁:
            行=自身._连接.execute('SELECT 标识,字节数,修改时间 FROM 对象 WHERE 标识 = ?',(自身._标识(哈希),)).fetchone()
        if 行 is None:
            raise 对象不存在错误(f'没有标识为 {哈希} 的对象')
        return {'标识':行[0],'字节数':行[1],'修改时间':行[2]}

    @property
    def 总字节数(自身)->int:
        '走整数列求和，不碰数据列。空表得 0'
        with 自身._锁:
            return 自身._连接.execute('SELECT coalesce(sum(字节数),0) FROM 对象').fetchone()[0]

    @property
    def 总文件数(自身)->int:
        '行数'
        with 自身._锁:
            return 自身._连接.execute('SELECT count(*) FROM 对象').fetchone()[0]

    def 文件清单(自身):
        '交出全部标识。先在锁内取完再 yield，不让游标活到锁外'
        with 自身._锁:
            标识列表=[行[0] for 行 in 自身._连接.execute('SELECT 标识 FROM 对象')]
        yield from 标识列表

    def close(自身):
        '关掉连接。重复调用直接返回'
        with 自身._锁:
            if 自身._连接 is None:
                return
            自身._连接.close()
            自身._连接=None
