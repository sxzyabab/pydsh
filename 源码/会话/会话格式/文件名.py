'每个按代寻址会话产物共享的规范原始日志基名'
import re
from .json import 会话格式版本

规范日志文件名=re.compile(r'^session(?:\.v([1-9][0-9]*))?\.jsonl$')

def 会话格式日志文件名(版本):
    """命名一个不可变会话格式代的原始 JSONL 日志。
    版本零保留原 session.jsonl；之后每代在 .jsonl 后缀前带小写数字 .vN 分量
    """
    代=会话格式版本(版本,'会话日志代次版本')
    return 'session.jsonl' if 代==0 else f'session.v{代}.jsonl'

def 解析会话格式日志文件名(文件名):
    """读取一个原始 JSONL 日志基名所命名的代。
    临时、大写、前导零、.v0 与带压缩后缀的名不规范
    """
    匹配=规范日志文件名.match(文件名)
    if 匹配 is None:
        return None
    if 匹配.group(1) is None:#无vN为版本零
        return 0
    版本=int(匹配.group(1))
    上限=9007199254740991#安全整数上限
    return 版本 if isinstance(版本,int) and abs(版本)<=上限 else None
