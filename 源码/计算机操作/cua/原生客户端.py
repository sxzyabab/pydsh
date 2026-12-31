'一个智能体一条到共享原生辅助进程的 JSONL 连接'
from __future__ import annotations
lazy import json,math,threading,time,uuid
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器
lazy from ...基础设施.通用工具 import 紧凑json编码
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .类型 import 原生运行配置
__all__=['原生错误','原生响应超限','协议帧拒绝','从协议错误帧','字节流','原生通道','原生客户端']

截图前缀='[cua-screenshot] '
诊断字节上限=8192

@数据类(frozen=True)
class 诊断记录:
    '截图诊断里留下的已知字段'
    请求号:str
    阶段:str
    耗时毫秒:int
    错误码:object=None

@数据类(frozen=True)
class 活动请求:
    '一条还没落定的原生请求'
    请求号:str
    兑现:object
    拒绝:object
    完成:object

class 原生错误(Exception):
    '原生拒绝或传输失败。种类看类型，消息由抛出处写完整'
    def __init__(自身,消息:str,原因:object=None):
        '原因是底下那次失败时挂上'
        super().__init__(消息)
        自身.message=消息#可追加的消息
        自身.cause=原因
        if isinstance(原因,BaseException):
            自身.__cause__=原因

    def 追加(自身,后缀:str):
        '把截图诊断接到同一次失败上'
        自身.message=自身.message+后缀
        自身.args=(自身.message,)#str 与 message 一致

class 原生响应超限(原生错误):
    '辅助进程响应超过配置的字节上限。这条让连接作废'

class 协议帧拒绝(原生错误):
    '辅助进程错误帧。code 是帧上的原码，只在这条边界上保留，进程内不拿它做分支'
    def __init__(自身,码:str,消息:str):
        '码保持帧里的字符串'
        super().__init__(消息)
        自身.code=码

def 从协议错误帧(码:str,消息:str)->原生错误:
    '错误帧的码只在这里变成类型。响应超限单独成类，其余码留在协议帧拒绝上'
    if 码=='NATIVE_RESPONSE_LIMIT':
        return 原生响应超限(消息)
    return 协议帧拒绝(码,消息)

class 字节流:
    '给连接两端用的事件字节流'

    def __init__(自身):
        '还没有监听者'
        自身._监听={}
        自身._已毁=False

    def 监听(自身,事件:str,回调:可调用)->可调用:
        '登记一个事件回调'
        自身._监听.setdefault(事件,[]).append(回调)
        def 取消():
            '摘掉这个回调'
            回调列表=自身._监听.get(事件,[])
            if 回调 in 回调列表:
                回调列表.remove(回调)
        return 取消

    def 发出(自身,事件:str,数据:object=None):
        '同步通知当前监听者'
        for 回调 in list(自身._监听.get(事件,[])):#拷贝，回调里可以再改
            if 数据 is None and 事件!='data':
                回调()
            else:
                回调(数据)

    def 销毁(自身,错误:object=None):
        '发出错误然后关闭。重复销毁无事发生'
        if 自身._已毁:
            return
        自身._已毁=True
        if 错误 is not None:
            自身.发出('error',错误)
        自身.发出('close')

    def 结束(自身):
        '正常结束，先 end 再 close'
        if 自身._已毁:
            return
        自身._已毁=True
        自身.发出('end')
        自身.发出('close')

class 原生通道:
    '一个智能体到原生操作的有序连接。标准输入、标准输出、关闭和等待关闭由平台提供方实现'

def 规整数(数值:object)->object:
    '整数值的浮点写成整数，与 JSON.stringify 一致'
    if isinstance(数值,float) and math.isfinite(数值) and 数值==int(数值):
        return int(数值)
    return 数值

def 是json(输入值:object)->bool:
    '有限 JSON 值'
    if 输入值 is None or isinstance(输入值,str) or isinstance(输入值,bool):
        return True
    if isinstance(输入值,int):
        return True
    if isinstance(输入值,float):
        return math.isfinite(输入值)
    if isinstance(输入值,list):
        return all(是json(元素) for 元素 in 输入值)
    if isinstance(输入值,dict):
        return all(isinstance(字段键,str) and 是json(元素) for 字段键,元素 in 输入值.items())
    return False

class 协议形状错误(Exception):
    '线路帧不符合回复或诊断'

    def __init__(自身):
        '固定说明'
        super().__init__('线路回复无效')

def 解析严格回复(输入值:object)->tuple:
    '恰好是结果或错误，多余键拒绝'
    if not isinstance(输入值,dict):
        raise 协议形状错误()
    键集合=set(输入值)
    if 键集合=={'id','result'}:
        if not isinstance(输入值['id'],str) or not 是json(输入值['result']):
            raise 协议形状错误()
        return ('result',输入值['id'],输入值['result'])
    if 键集合=={'id','error'}:
        错误=输入值['error']
        if not isinstance(输入值['id'],str) or not isinstance(错误,dict) or set(错误)!={'code','message'}:
            raise 协议形状错误()
        if not isinstance(错误['code'],str) or len(错误['code'])==0 or not isinstance(错误['message'],str):
            raise 协议形状错误()
        return ('error',输入值['id'],错误['code'],错误['message'])
    raise 协议形状错误()

def 解析诊断(输入值:object)->tuple:
    '截图诊断。未知字段丢掉，不进入保留记录'
    if not isinstance(输入值,dict) or 输入值.get('type')!='diagnostic':
        raise 协议形状错误()
    if not isinstance(输入值.get('requestId'),str) or not isinstance(输入值.get('stage'),str):
        raise 协议形状错误()
    经过=输入值.get('elapsedMs')
    if isinstance(经过,bool) or not isinstance(经过,(int,float)) or not math.isfinite(经过) or 经过<0:
        raise 协议形状错误()
    错误码=None
    if 'errorCode' in 输入值 and 输入值['errorCode'] is not None:
        if not isinstance(输入值['errorCode'],str):
            raise 协议形状错误()
        错误码=输入值['errorCode']
    记录=诊断记录(输入值['requestId'],输入值['stage'],规整数(经过),错误码)
    return ('diagnostic',记录)

def 解析线路(输入值:object)->tuple:
    '先试严格回复，再试诊断'
    try:
        return 解析严格回复(输入值)
    except 协议形状错误:
        return 解析诊断(输入值)

class 原生客户端:
    '一个智能体拥有这条连接和它的原生句柄'

    def __init__(自身,所有者:上下文,配置:原生运行配置,创建通道:可调用,报告诊断:可调用|None=None):
        '打开平台连接。诊断汇聚点看不到捕获内容'
        自身._配置=配置
        自身._报告诊断=报告诊断
        自身._缓冲片=[]
        自身._缓冲字节=0
        自身._失败错误=None
        自身._已开始释放=False
        自身._诊断=[]
        自身._诊断字节=0
        自身._丢掉过诊断=False
        自身._活动=None
        自身._锁=threading.Lock()
        自身._释放完成=threading.Event()
        自身._通道=创建通道(所有者,配置)
        自身._通道.标准输出.监听('data',自身._接收)
        自身._通道.标准输出.监听('error',自身._输出错误)
        自身._通道.标准输出.监听('end',自身._输出结束)
        自身._通道.标准输出.监听('close',自身._输出关闭)
        自身._通道.标准输入.监听('error',自身._输入错误)
        def 监视完成():
            '连接自己结束时让句柄失效'
            try:
                自身._通道.等待关闭()
                自身._失败(原生错误('原生连接已关闭；请重新获取应用程序句柄'))#正常退出也要换句柄
            except Exception as 错误:
                自身._失败(原生错误('原生连接失败',错误))
        threading.Thread(target=监视完成,daemon=True).start()#不挡住进程退出

    def _输出错误(自身,错误:object):
        '标准输出失败'
        自身._失败(原生错误('原生连接失败：'+错误消息(错误),错误))

    def _输出结束(自身):
        '标准输出结束'
        自身._失败(原生错误('原生连接已结束；请重新获取应用程序句柄'))

    def _输出关闭(自身):
        '标准输出关闭'
        自身._失败(原生错误('原生连接已关闭；请重新获取应用程序句柄'))

    def _输入错误(自身,错误:object):
        '写入失败'
        自身._失败(原生错误('写入原生请求失败',错误))

    @property
    def 已释放(自身)->bool:
        '这条连接是否已经丢掉保留的原生状态'
        return 自身._失败错误 is not None

    def 释放(自身):
        '等当前请求自己结束，再关闭连接并清两端'
        # 先等当前请求自己结束，避免关掉后还拒绝它
        with 自身._锁:
            活动=自身._活动
        if 活动 is not None:
            活动.完成.wait()
            with 自身._锁:
                if 自身._活动 is 活动:
                    自身._活动=None
        if 自身._失败错误 is None:
            自身._通道.关闭()
        # 清理线程只启动一次，调用方都等到两端销毁
        with 自身._锁:
            开始=not 自身._已开始释放
            自身._已开始释放=True
        if 开始:
            def 清理():
                '等待通道关闭后再销毁两端'
                try:
                    自身._通道.等待关闭()
                finally:
                    自身._通道.标准输出.销毁()
                    自身._通道.标准输入.销毁()
                    自身._释放完成.set()
            threading.Thread(target=清理,daemon=True).start()
        自身._释放完成.wait()

    def 请求(自身,方法:str,参数:dict,调用标识:str|None=None)->object:
        '发送一次操作。原生拒绝保留连接；传输失败则句柄失效，墙钟到点抛超时'
        # 连接已死或上一次还没结束时不发新帧
        if 自身.已释放:
            自身.释放()
            raise 原生错误('辅助进程已关闭；请重新获取应用程序句柄',自身._失败错误)
        if 自身._活动 is not None:
            raise 原生错误('请按顺序等待原生操作')
        标识=调用标识 if 调用标识 is not None else str(uuid.uuid4())
        捕获=方法=='screenshot'#截图才收诊断
        自身._诊断=[]
        自身._诊断字节=0
        自身._丢掉过诊断=False
        开始=time.perf_counter()
        帧=紧凑json编码({'id':标识,'method':方法,'params':参数})+'\n'
        if len(帧.encode('utf-8'))>自身._配置.最大请求字节:
            raise 原生错误('请求在发出前就超过了配置的字节上限')
        盒子={}
        完成=threading.Event()
        已中断=None
        原生失败值=None
        def 解决(结果值:object):
            '成功结算'
            盒子['值']=结果值
            完成.set()
        def 拒绝(错误:object):
            '失败结算'
            nonlocal 原生失败值
            原生失败值=错误
            盒子['错误']=错误
            完成.set()
        自身._活动=活动请求(标识,解决,拒绝,完成)
        if 捕获:
            自身._诊断消息(截图前缀+紧凑json编码({'requestId':标识,'stage':'host.dispatch','elapsedMs':0}))
        取消截止=None
        超时毫秒=min(自身._配置.超时毫秒,自身._配置.截图超时毫秒) if 捕获 else 自身._配置.超时毫秒#截图用更紧的截止
        def 超时():
            '超过截止时记下超时并叫醒等待'
            nonlocal 已中断
            if 已中断 is None:
                已中断=原生错误('操作超过了 '+str(超时毫秒)+' 毫秒')
                完成.set()
        取消截止=线程调度器.排期(超时毫秒,超时)
        抛出=None
        返回值=None
        # 传输失败优先于超时，超时优先于原生拒绝
        try:
            def 请求写完(失败:object=None):
                '请求帧写失败则连接失效'
                if 失败 is not None:
                    自身._失败(原生错误('写入辅助进程请求失败',失败))
            try:
                自身._通道.标准输入.写入(帧,请求写完)
            except Exception as 错误:
                自身._失败(原生错误('写入辅助进程请求失败',错误))
            完成.wait()
            if 自身._失败错误 is not None:
                raise 自身._失败错误
            if 已中断 is not None:
                raise 已中断
            if '错误' in 盒子:
                raise 盒子['错误']
            if 捕获:
                经过=规整数((time.perf_counter()-开始)*1000)
                自身._诊断消息(截图前缀+紧凑json编码({'requestId':标识,'stage':'host.reply','elapsedMs':经过}))
            返回值=盒子.get('值')
        except Exception as 错误:
            if 已中断 is not None and 自身._失败错误 is None:
                抛出=已中断
            else:
                抛出=错误
        finally:
            # 停截止；传输失败先释放。截图诊断接到失败上，也发给宿主
            if 取消截止 is not None:
                取消截止()
            try:
                if 自身._失败错误 is not None:
                    自身.释放()
            finally:
                if 捕获:
                    诊断文本=自身._截图诊断()
                    失败=自身._失败错误 or 已中断 or 原生失败值
                    if 失败 is not None and 诊断文本:
                        失败.追加('\nScreenshot diagnostics:\n'+诊断文本)
                    if 诊断文本:
                        自身._诊断消息(诊断文本)
                    经过=规整数((time.perf_counter()-开始)*1000)
                    自身._诊断消息(截图前缀+紧凑json编码({'requestId':标识,'stage':'host.settled','elapsedMs':经过}))
        if 抛出 is not None:
            raise 抛出
        return 返回值

    def _截图诊断(自身)->str:
        '拼出有界诊断缓冲'
        记录=list(自身._诊断)
        if 自身._丢掉过诊断:
            记录.insert(0,'[Earlier screenshot diagnostic records were discarded from the bounded diagnostic buffer.]')
        return '\n'.join(记录)

    def _保留诊断(自身,诊断记录:诊断记录):
        '只保留当前请求的诊断，超出 8192 字节就丢掉更早的'
        if 自身._活动 is None or 诊断记录.请求号!=自身._活动.请求号:
            return
        载荷={'requestId':诊断记录.请求号,'stage':诊断记录.阶段,'elapsedMs':诊断记录.耗时毫秒}
        if 诊断记录.错误码 is not None:
            载荷['errorCode']=诊断记录.错误码
        诊断行=截图前缀+紧凑json编码(载荷)
        自身._诊断.append(诊断行)
        自身._诊断字节+=len(诊断行.encode('utf-8'))
        while 自身._诊断字节>诊断字节上限:
            if len(自身._诊断)==0:
                raise AssertionError('诊断字节必须属于保留的记录')
            丢掉的行=自身._诊断.pop(0)
            自身._诊断字节-=len(丢掉的行.encode('utf-8'))
            自身._丢掉过诊断=True

    def _诊断消息(自身,消息:str):
        '诊断消费方不能替换原生结果，也不能挡住进程清理'
        if 自身._报告诊断 is None:
            return
        try:
            自身._报告诊断(消息)
        except Exception:
            return

    def _失败(自身,错误:原生错误):
        '第一条传输失败留下，并拒绝当前请求、关闭连接'
        with 自身._锁:
            if 自身._失败错误 is not None:
                return
            自身._失败错误=错误
            自身._缓冲片=[]
            自身._缓冲字节=0
            活动=自身._活动
            自身._活动=None
        if 活动 is not None:
            活动.拒绝(错误)
        自身._通道.关闭()

    def _接收(自身,数据块:object):
        '按换行切帧。超限在保留下一块之前失败'
        # 文本按 UTF-8 计字节；已经失败的连接不再留下
        if isinstance(数据块,str):
            数据块=数据块.encode('utf-8')
        else:
            数据块=bytes(数据块)
        成帧=[]
        超限=False
        with 自身._锁:
            if 自身._失败错误 is not None:
                return
            偏移=0
            while 偏移<len(数据块):
                换行=数据块.find(10,偏移)#LF
                结束=len(数据块) if 换行<0 else 换行+1
                字节片=数据块[偏移:结束]
                if 自身._缓冲字节+len(字节片)>自身._配置.最大响应字节:
                    超限=True
                    break
                自身._缓冲片.append(字节片)
                自身._缓冲字节+=len(字节片)
                if 换行>=0:
                    成帧.append(b''.join(自身._缓冲片))
                    自身._缓冲片=[]
                    自身._缓冲字节=0
                偏移=结束
        if 超限:
            自身._失败(原生响应超限('辅助进程响应超过了配置的字节上限'))
            return
        for 帧 in 成帧:
            自身._接收帧(帧)

    def _接收帧(自身,帧:bytes):
        '解析一帧。协议失败让连接失效'
        # 非法 UTF-8 或线路形状都让连接失效
        try:
            文本行=帧[:-1].decode('utf-8')
            回复=解析线路(json.loads(文本行))
        except Exception as 错误:
            自身._失败(原生错误('辅助进程返回了无效响应；请重新获取应用程序句柄',错误))
            return
        if 回复[0]=='diagnostic':
            with 自身._锁:
                try:
                    自身._保留诊断(回复[1])
                except Exception as 错误:
                    留错=错误
                else:
                    留错=None
            if 留错 is not None:
                自身._失败(原生错误('辅助进程返回了无效响应；请重新获取应用程序句柄',留错))
            return
        # 没有对上的请求也是协议失败；响应超限同时让连接失效
        with 自身._锁:
            活动=自身._活动
            if 活动 is None or 回复[1]!=活动.请求号:
                活动=None
                不符=True
            else:
                自身._活动=None
                不符=False
        if 不符:
            自身._失败(原生错误('辅助进程返回了无效响应；请重新获取应用程序句柄',协议形状错误()))
            return
        if 回复[0]=='error':
            错误=从协议错误帧(回复[2],回复[3])
            if isinstance(错误,原生响应超限):
                自身._失败(错误)
            活动.拒绝(错误)
        else:
            活动.兑现(回复[2])

def 错误消息(错误:object)->str:
    '优先用错误自己的 message'
    消息=getattr(错误,'message',None)
    if isinstance(消息,str) and len(消息)>0:
        return 消息
    return str(错误)
