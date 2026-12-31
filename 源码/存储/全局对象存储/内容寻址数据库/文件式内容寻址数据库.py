'文件系统上的内容寻址对象库：摘要前两位分桶，暂存目录落盘后改名发布'
import hashlib,os,secrets
from ..协议 import 内容寻址存储库
from ..异常 import 对象不存在错误,数据格式错误,标识格式错误
from ....工具.原子写入 import 原子发布工具
__all__=['文件式内容寻址对象库']

暂存目录名='临时'#写入中的对象先落在这里，布局见 .文档/存储架构/pydsh存储架构.md

class 文件式内容寻址对象库(内容寻址存储库):
    '目录树上的不可变对象。同一份字节只有一个文件'
    def __init__(自身,根:str):
        自身.根=os.path.abspath(根)

    def _路径(自身,哈希:str)->str:
        '前两位分桶。转小写与形态校验都只在这里，七个调用点共用同一个入口'
        if not isinstance(哈希,str):
            raise 标识格式错误(f'标识必须是 64 位十六进制字符串，实际是 {type(哈希).__name__}')
        哈希=哈希.lower()#调用方给大写也认，盘上的名字永远是纯小写
        if len(哈希)!=64 or 哈希.strip('0123456789abcdef'):
            raise 标识格式错误(f'标识必须是 64 位十六进制字符串（a-f 不区分大小写），实际是 {哈希!r}')
        return os.path.join(自身.根,哈希[:2],哈希)

    def 写入(自身,字节)->str:
        '写暂存目录，落盘后改名进桶，再同步桶目录。崩在任何一步都只留下暂存名，不会留下半截对象'
        try:
            哈希=hashlib.sha256(字节).hexdigest()
        except TypeError as 错误:
            #以 hashlib 为准：它接受任何支持缓冲协议的对象，这里只补消息不自定白名单
            raise 数据格式错误(
                f'要写入的数据必须支持缓冲协议（bytes、bytearray、memoryview 等），'
                f'实际是 {type(字节).__name__}',
            ) from 错误
        路径=自身._路径(哈希)
        if os.path.exists(路径):
            return 哈希#同一份字节只存一次
        桶目录=os.path.dirname(路径)
        os.makedirs(桶目录,exist_ok=True)
        原子发布工具.同步目录(自身.根)#桶目录在根里的名字要马上落盘，不能等改名之后
        暂存=os.path.join(自身.根,暂存目录名)
        os.makedirs(暂存,exist_ok=True)
        临时=os.path.join(暂存,secrets.token_hex(8)+'.tmp')
        try:
            #先把完整字节写进暂存文件并 fsync：改名只切换目录项，不把数据落到盘上
            标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
            描述符=os.open(临时,标志)
            try:
                已写字节=0
                while 已写字节<len(字节):
                    已写字节+=os.write(描述符,字节[已写字节:])
                os.fsync(描述符)
            finally:
                os.close(描述符)
            os.replace(临时,路径)
        except OSError:
            try:
                os.remove(临时)
            except FileNotFoundError:
                pass#临时名可能根本没建出来
            raise
        #改名只改内存里的目录项，桶目录要单独同步。桶目录本身已在建完时就同步过根
        原子发布工具.同步目录(桶目录)
        return 哈希

    def 读取(自身,哈希:str)->bytes:
        '整份读进内存。不走 打开，省一次方法转发'
        路径=自身._路径(哈希)
        try:
            with open(路径,'rb') as 文件:
                return 文件.read()
        except FileNotFoundError as 错误:
            raise 对象不存在错误(f'没有标识为 {哈希} 的对象') from 错误

    def 打开(自身,哈希:str):
        '交出只读文件流'
        路径=自身._路径(哈希)
        try:
            return open(路径,'rb')
        except FileNotFoundError as 错误:
            raise 对象不存在错误(f'没有标识为 {哈希} 的对象') from 错误

    def 存在(自身,哈希:str)->bool:
        '只查盘上有没有这个名字'
        return os.path.isfile(自身._路径(哈希))

    def 删除(自身,哈希:str)->bool:
        '返回删除前是否存在'
        try:
            os.remove(自身._路径(哈希))
        except FileNotFoundError:
            return False
        return True

    def 元数据(自身,哈希:str)->dict:
        '只取文件信息，不读内容。修改时间是文件最后一次被动过的时刻，不是对象写入时刻'
        try:
            状态=os.stat(自身._路径(哈希))
        except FileNotFoundError as 错误:
            raise 对象不存在错误(f'没有标识为 {哈希} 的对象') from 错误
        return {'标识':哈希,'字节数':状态.st_size,'修改时间':状态.st_mtime}

    def 文件清单(自身):
        '按桶扫盘交出标识。暂存目录里是写入中的对象，不算对象'
        if not os.path.isdir(自身.根):
            return#空库还没建过任何目录
        with os.scandir(自身.根) as 桶列表:
            for 桶 in 桶列表:
                if not 桶.is_dir() or 桶.name==暂存目录名:
                    continue
                with os.scandir(桶.path) as 对象列表:
                    for 对象 in 对象列表:
                        if 对象.is_file() and not 对象.name.startswith('.'):
                            yield 对象.name

    @property
    def 总字节数(自身)->int:
        '自己扫一遍求和。DirEntry 的 stat 取目录项缓存，不再按名字拼路径重查'
        合计=0
        if not os.path.isdir(自身.根):
            return 0
        with os.scandir(自身.根) as 桶列表:
            for 桶 in 桶列表:
                if not 桶.is_dir() or 桶.name==暂存目录名:
                    continue
                with os.scandir(桶.path) as 对象列表:
                    for 对象 in 对象列表:
                        if 对象.is_file() and not 对象.name.startswith('.'):
                            合计+=对象.stat().st_size
        return 合计

    @property
    def 总文件数(自身)->int:
        '自己扫一遍计数'
        合计=0
        if not os.path.isdir(自身.根):
            return 0
        with os.scandir(自身.根) as 桶列表:
            for 桶 in 桶列表:
                if not 桶.is_dir() or 桶.name==暂存目录名:
                    continue
                with os.scandir(桶.path) as 对象列表:
                    for 对象 in 对象列表:
                        if 对象.is_file() and not 对象.name.startswith('.'):
                            合计+=1
        return 合计
