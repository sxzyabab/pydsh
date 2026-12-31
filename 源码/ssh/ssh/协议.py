from __future__ import annotations
lazy import json,threading,uuid
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .长度前缀帧 import 编码长度前缀帧,长度前缀帧解码器,帧协议错误
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .异常 import ssh错误,从线协议造错误,线协议码,线协议名
if 仅类型检查:
    from .流安全 import 流面

__all__=['ssh协议版本','ssh进程句柄上限','ssh文本流上限','ssh请求对等']

ssh协议版本=2
ssh进程句柄上限=128
ssh文本流上限=128

管理限额={
    'heartbeat':1,
    'close':1,
    'process.terminate':ssh进程句柄上限,
    'fs.streamClose':ssh文本流上限,
}

class 协议工具:
    '请求分类与操作错误包装'

    @staticmethod
    def 请求分类(方法:str)->str:
        '管理方法用自己的限额'
        return 方法 if 方法 in 管理限额 else 'ordinary'

    @staticmethod
    def 操作错误(错误:object)->BaseException:
        '非异常则包一层'
        return 错误 if isinstance(错误,BaseException) else ssh错误(str(错误))

class ssh请求对等:
    '拥有未决调用；断连拒绝含糊操作，从不重放'
    def __init__(自身,输入流:流面,输出流:流面,最大帧字节:int,最大未决:int,处理:可调用|None=None):
        '登记读写错误并开读线程'
        自身.输入=输入流
        自身.输出=输出流
        自身.最大帧字节=最大帧字节
        自身.处理=处理#入站处理成功就返回结果，失败就抛出
        自身.未决={}
        自身.活动={}
        自身.写锁=threading.Lock()
        自身.排队字节=0
        自身.失败=None
        自身.关闭回调=[]
        自身._出站额度={'ordinary':threading.BoundedSemaphore(最大未决)}
        自身._入站额度={'ordinary':threading.BoundedSemaphore(最大未决)}
        for 方法,份数 in 管理限额.items():
            自身._出站额度[方法]=threading.BoundedSemaphore(份数)
            自身._入站额度[方法]=threading.BoundedSemaphore(份数)
        def 流出错(错误:object=None):
            '关闭对等'
            自身.关闭() if 错误 is None else 自身.关闭(协议工具.操作错误(错误))
        自身.输入.登记监听('error',流出错)
        自身.输出.登记监听('error',流出错)
        自身.输出.登记监听('close',流出错)
        threading.Thread(target=自身.读取帧).start()

    def 请求(自身,方法:str,参数:object,模式:可调用)->object:
        '调用线程等到响应。成功返回经模式校验的值；传输失败、远端错误或校验失败则抛出'
        if 自身.失败 is not None:
            raise 自身.失败
        种类=协议工具.请求分类(方法)
        额度=自身._出站额度[种类]
        if not 额度.acquire(blocking=False):
            raise ssh错误('SSH 助手待处理请求已达上限')
        标识=str(uuid.uuid4())
        完成位=Future()
        自身.未决[标识]=完成位
        try:
            自身.发送({'type':'request','id':标识,'method':方法,'params':参数})
        except BaseException as 错误:#发出失败就不会再有响应
            自身.未决.pop(标识,None)
            额度.release()
            raise 协议工具.操作错误(错误)
        try:
            return 模式(完成位.result())
        finally:#迟到的响应已经对不上这次登记
            自身.未决.pop(标识,None)
            额度.release()

    def 关闭(自身,错误:object=None):
        '不声称回滚。在途请求以同一错误结束'
        if 自身.失败 is not None:
            return
        自身.失败=错误 if 错误 is not None else ssh错误('SSH 连接已丢失；远端操作结局与清理情况未知')
        在途=list(自身.未决.items())
        自身.未决.clear()#先清空，后面才把在途请求判失败
        for 标识,完成位 in 在途:
            if not 完成位.done():
                完成位.set_exception(自身.失败)
        for 回调 in 自身.关闭回调:
            回调(自身.失败)

    def 发送(自身,协议帧:dict):
        '4 字节大端长度加 JSON'
        if 自身.失败 is not None:
            raise 自身.失败
        帧正文=紧凑json编码(协议帧).encode('utf-8')
        if len(帧正文)>自身.最大帧字节 or 自身.排队字节+len(帧正文)+4>自身.最大帧字节*2:#写队列按两帧封顶
            raise ssh错误('SSH 助手帧或写队列超出上限')
        帧字节=编码长度前缀帧(帧正文)
        with 自身.写锁:
            自身.排队字节+=len(帧字节)
            try:
                自身.输出.写(帧字节)
            finally:
                自身.排队字节-=len(帧字节)

    def 读取帧(自身):
        '按长度帧切分'
        try:
            解码器=长度前缀帧解码器(自身.最大帧字节)
            while True:
                数据块=自身.输入.读(65536)
                if not 数据块:
                    break
                try:
                    载荷列表=解码器 << 数据块
                except 帧协议错误:
                    raise ssh错误('SSH 助手发来了无效的帧长度')
                for 载荷 in 载荷列表:
                    自身.收取(json.loads(载荷.decode('utf-8')))
            if 解码器.未消费字节数>0:
                raise ssh错误('SSH 助手在一帧中途断开；结局未知')
            raise ssh错误('SSH 助手已断开；结局未知')
        except (json.JSONDecodeError,UnicodeDecodeError,OSError,ValueError,KeyError,ssh错误) as 错误:
            自身.关闭(协议工具.操作错误(错误))

    def 收取(自身,协议帧:dict):
        '结果、错误或入站请求'
        类型=协议帧['type'] if 'type' in 协议帧 else None
        #应答写回原来的完成位；对不上或已经落定就丢掉
        if 类型=='result' or 类型=='error':
            标识=协议帧['id'] if 'id' in 协议帧 else None
            完成位=自身.未决.pop(标识,None) if 标识 is not None else None
            if 完成位 is None or 完成位.done():
                return
            if 类型=='result':
                完成位.set_result(协议帧['value'] if 'value' in 协议帧 else None)
            else:
                错误体=协议帧['error'] if 'error' in 协议帧 else {}
                消息=错误体['message'] if 'message' in 错误体 else ''
                码=错误体['code'] if 'code' in 错误体 else None
                完成位.set_exception(从线协议造错误(消息,码))
            return
        if 类型=='cancel':
            return
        #入站请求先占额度，再在线程里处理并回帧
        方法=协议帧['method'] if 'method' in 协议帧 else ''
        种类=协议工具.请求分类(方法)
        额度=自身._入站额度[种类]
        if 自身.处理 is None or 协议帧['id'] in 自身.活动 or not 额度.acquire(blocking=False):
            raise ssh错误('SSH 助手收到了意外或过量的请求')
        自身.活动[协议帧['id']]=种类
        def 摘活动():
            '处理落定且回帧结束后摘掉活动登记并还额度'
            自身.活动.pop(协议帧['id'],None)
            额度.release()
        def 回结果(完成值:object):
            '处理返回后回结果帧；回帧失败则关对等'
            try:
                自身.发送({'type':'result','id':协议帧['id'],'value':完成值})
            except Exception as 错误:
                自身.关闭(协议工具.操作错误(错误))
            finally:
                摘活动()
        def 回错误(错误:object):
            '处理拒绝后回错误帧；回帧失败则关对等'
            try:
                细节=协议工具.操作错误(错误)
                错误码=线协议码(细节)
                错误帧体={'name':线协议名(细节),'message':str(细节)}
                if 错误码 is not None:
                    错误帧体['code']=错误码
                自身.发送({'type':'error','id':协议帧['id'],'error':错误帧体})
            except Exception as 错误2:
                自身.关闭(协议工具.操作错误(错误2))
            finally:
                摘活动()
        def 处理体():
            '在线程里调用处理函数，成功回结果帧，失败回错误帧'
            try:
                处理结果=自身.处理(方法,协议帧['params'] if 'params' in 协议帧 else None)
            except Exception as 错误:
                回错误(错误)
                return
            回结果(处理结果)
        threading.Thread(target=处理体).start()
