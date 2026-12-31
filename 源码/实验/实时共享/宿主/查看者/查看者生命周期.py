'一个查看者读者的寿命：流、调用、对等和分享拒绝。关掉分享或读者时不碰已经在跑的流、对等和调用'
from __future__ import annotations
lazy from .....基础设施.通用工具 import 当前毫秒
lazy from dataclasses import dataclass as 数据类
lazy from ....liveshare协议 import 身份工具
lazy from ..分叉.分叉策略 import 判断已过期
lazy from .查看者主体 import 构造分享查看者主体
lazy from .查看者访问策略 import 源写不可用

__all__=['分享寿命拒绝','创建查看者生命周期']

@数据类(frozen=True)
class 调用记录:
    '一次还没结束的查看者调用'
    分享号:str
    行动者:object
    控制器:object
    信号:object
    刷新中:bool=False

@数据类(frozen=True)
class 对等记录:
    '一个分享上一个读者的 Peer'
    分享号:str
    行动者:object
    对等体:object

@数据类(frozen=True)
class 查看者寿命:
    '读者寿命上的拒绝、流和对等操作'
    分享拒绝:object
    访问拒绝:object
    可信状态:object
    刷新准入:object
    开始调用:object
    结束调用:object
    对等:object
    流于:object
    开流中:object
    预留打开:object
    放开预留:object
    登记流:object
    释放:object
    流仍是当前:object
    持有执行:object
    复检准入:object
    关闭分享:object
    关闭查看者流:object
    关闭:object

def 同一行动者(左侧:object,右侧:object)->bool:
    '整条身份键相同才是同一个人'
    return 身份工具.身份键(左侧)==身份工具.身份键(右侧)

def 分享寿命拒绝(分享:object)->dict|None:
    '停了或过期就拒绝新请求。没有分享状态时不发明拒绝'
    if 分享 is None:
        return None
    if 分享.stopped:
        return {'status':403,'body':{'error':'share-stopped','message':'这个分享已停止'}}
    if 判断已过期(分享.expiresAt,当前毫秒()):
        return {'status':403,'body':{'error':'share-expired','message':'这个分享已过期'}}
    return None

def 创建查看者生命周期(依赖:dict)->查看者寿命:
    '建一份读者寿命。拒绝和资源都从这里走。已经发出的调用、流和对等自己结束'
    流表={}
    调用集=set()
    打开中={}
    执行表={}
    对等表={}

    def 拼接流键(分享标识:str,标识:object)->str:
        return 分享标识+'\0'+str(标识)

    def 对等键(分享标识:str,行动者:dict)->str:
        return 分享标识+'\0'+身份工具.身份键(行动者)

    def 分享拒绝(分享标识:str,行动者:dict)->dict|None:
        '寿命拒绝在前，准入没了是 viewer-not-authorized'
        读取状态=依赖.get('forkStateOf')
        寿命=分享寿命拒绝(None if 读取状态 is None else 读取状态(分享标识))
        if 寿命 is not None:
            return 寿命
        仍准入=依赖.get('viewerStillAdmitted')
        if 仍准入 is None:
            return None
        if 仍准入(分享标识,行动者):
            return None
        return {'status':403,'body':{'error':'viewer-not-authorized','message':'这个查看者不再持有此分享的访问权'}}

    def 访问拒绝(分享标识:str,行动者:dict,动作:str,会话标识:object,具体:bool)->dict|None:
        '策略拒绝写成页面能看的 403'
        拒绝函数=依赖.get('writeRefusal')
        if 拒绝函数 is None:
            return None
        原因=拒绝函数(构造分享查看者主体(分享标识,行动者),动作,会话标识,具体)
        if 原因 is None:
            return None
        码='source-write-unavailable' if isinstance(原因,源写不可用) else 原因
        return {'reason':原因,'status':403,'body':{'error':码}}

    def 可信状态(分享标识:str,行动者:dict,动作:str,源:object)->dict|None:
        '先寿命，再具体写拒绝'
        return 分享拒绝(分享标识,行动者) or 访问拒绝(分享标识,行动者,动作,源,True)

    def 刷新准入(分享标识:str,信号:object=None):
        '正在刷新的那次调用打上标记。不把信号交给下面的读取'
        当前=None
        for 调用 in 调用集:
            if 调用.信号 is 信号:
                当前=调用
                break
        if 当前 is not None:
            object.__setattr__(当前,'刷新中',True)#冻结记录仍在调用集里，按身份认这一条
        try:
            刷新=依赖.get('refreshAdmission')
            if 刷新 is not None:
                刷新(分享标识)
        finally:
            if 当前 is not None:
                object.__setattr__(当前,'刷新中',False)#冻结记录仍在调用集里，按身份认这一条

    def 对等(分享标识:str,行动者:dict)->object:
        '一个分享加一个读者共用一条 Peer。不在这里拆掉'
        连接=依赖.get('connection')
        if 连接 is None or not hasattr(连接,'createPeer'):
            return None
        现有对等=对等表.get(对等键(分享标识,行动者))
        if 现有对等 is not None:
            信号=getattr(现有对等.对等体,'signal',None)
            if 信号 is None or not getattr(信号,'aborted',False):
                return 现有对等.对等体
        同伴=连接.createPeer({'principal':构造分享查看者主体(分享标识,行动者)})
        对等表[对等键(分享标识,行动者)]=对等记录(分享标识,行动者,同伴)
        return 同伴

    def 流仍是当前(分享标识:str,标识:object,流:object)->bool:
        '表里还是这一条'
        return 流表.get(拼接流键(分享标识,标识)) is 流

    def 释放迭代(流:object):
        '这一条流自己读完之后，通知迭代器结束'
        迭代=流.迭代器
        归还=None if 迭代 is None else getattr(迭代,'close',None)
        if 归还 is not None:
            try:
                归还()
            except Exception:
                return

    def 释放(分享标识:str,标识:object):
        '表里这条流已经读完，或同一标识要换一条新的'
        流键=拼接流键(分享标识,标识)
        打开中.pop(流键,None)
        流=流表.pop(流键,None)
        if 流 is None:
            return
        释放迭代(流)

    def 开始调用(分享标识:str,行动者:object,控制器:object,信号:object)->调用记录:
        调用=调用记录(分享标识,行动者,控制器,信号)
        调用集.add(调用)
        return 调用

    def 结束调用(调用:调用记录):
        调用集.discard(调用)

    def 流于(分享标识:str,标识:object)->object:
        return 流表.get(拼接流键(分享标识,标识))

    def 开流中(分享标识:str,标识:object)->object:
        return 打开中.get(拼接流键(分享标识,标识))

    def 预留打开(分享标识:str,标识:object,预留:object):
        打开中[拼接流键(分享标识,标识)]=预留

    def 放开预留(分享标识:str,标识:object,预留:object)->bool:
        流键=拼接流键(分享标识,标识)
        if 打开中.get(流键) is not 预留:
            return False
        打开中.pop(流键,None)
        return True

    def 登记流(流:object):
        流表[拼接流键(流.分享号,流.流标识)]=流

    def 持有执行(孩子会话标识:str,释放执行:object):
        执行表[孩子会话标识]=释放执行

    def 复检准入(分享标识:str):
        '准入没了就丢掉还没打开的预留。已经在跑的流和对等留着'
        for 流键,持有 in list(打开中.items()):
            if 持有.分享号!=分享标识 or 分享拒绝(分享标识,持有.行动者) is None:
                continue
            打开中.pop(流键,None)

    def 关闭分享(分享标识:str):
        '分享停了只丢掉还没打开的预留。已经在跑的流、对等和调用留着'
        for 流键,预留 in list(打开中.items()):
            if 预留.分享号!=分享标识:
                continue
            打开中.pop(流键,None)
        分叉=依赖.get('forks')
        for 孩子 in list(执行表):
            记录=None if 分叉 is None else 分叉.查找孩子(孩子)
            if 记录 is None or 记录.shareId!=分享标识:
                continue
            执行表.pop(孩子,None)

    def 关闭查看者流(分享标识:str,查看者:dict)->int:
        '这个读者还没打开的预留丢掉。已经在跑的流和对等留着'
        丢掉数=0
        for 流键,预留 in list(打开中.items()):
            if 预留.分享号!=分享标识 or not 同一行动者(预留.行动者,查看者):
                continue
            打开中.pop(流键,None)
            丢掉数=丢掉数+1
        return 丢掉数

    def 关闭():
        '宿主拆掉时只丢掉还没打开的预留。已经在跑的流、对等和调用留着'
        打开中.clear()
        执行表.clear()

    return 查看者寿命(
        分享拒绝,访问拒绝,可信状态,
        刷新准入,开始调用,结束调用,
        对等,流于,开流中,
        预留打开,放开预留,登记流,释放,
        流仍是当前,持有执行,
        复检准入,关闭分享,
        关闭查看者流,关闭,
    )
