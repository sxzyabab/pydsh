'一条可作答的提问，以及计划审阅的收窄'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import secrets,time
lazy from dataclasses import dataclass
lazy from ....工具.线程调度 import 线程调度器
lazy from ..异常 import 用户提问错误,提问已取消,提问已超时
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=[
    '计划审阅','提问选项','提问问题','提问答案','卡片快照','倒计时','瀑布通道',
    '待答提问','计划审阅于','结算撰写','读问题','读答案','已移除卡片',
]

无名提问前缀=None#同一次加载共用，避免没名字的旧卡片复用草稿
下一提问键=0#没带调用标识的卡片序号


def 现在()->int:
    '服务端时钟的毫秒'
    return int(time.time()*1000)


def 取无名前缀()->str:
    '第一次需要时生成 16 字节，之后一直用这一份'
    global 无名提问前缀
    if 无名提问前缀 is not None:
        return 无名提问前缀
    无名提问前缀=secrets.token_hex(16)
    return 无名提问前缀


def 结算撰写(结算:可调用,失败句:str):
    '''调用结算。Exception 原样抛出，其余 BaseException 包成失败句再抛。
    包的只是非 Exception 的中止：它们没有可读的文字，宿主会当成崩溃。
    '''
    try:
        结算()
    except Exception:
        raise
    except BaseException as 错误:
        包装=Exception(失败句)
        包装.__cause__=错误
        raise 包装


@dataclass(frozen=True)
class 提问选项:
    '一个可点的选项。说明缺席时只有标签'
    标签:str
    说明:str|None=None


@dataclass(frozen=True)
class 提问问题:
    '''一道提问。选项是空元时只有自由输入。
    眉题与细节只用于展示，缺席时没有；
    意图是线协议原样，只有计划审阅读它。'''
    编号:str
    题干:str
    眉题:str|None=None
    细节:str|None=None
    选项:tuple=()
    多选:bool=False
    意图:dict|None=None


@dataclass(frozen=True)
class 提问答案:
    '一道题的作答记录。选择是选项原文标签，自定义是去掉外层空白的自由文本'
    编号:str
    选择:tuple
    自定义:str


@dataclass(frozen=True)
class 倒计时:
    '一次前台等待的剩余时间。在走 为假表示已经停表，剩余毫秒 是停下时的值'
    剩余毫秒:int
    在走:bool


@dataclass(frozen=True)
class 瀑布通道:
    '''一条转发来的瀑布在本地的一端。
    解决、拒绝、委托 都由卡片调用，结算只让第一个生效。
    截止 是客户端毫秒截止时刻；接上前台认领之前由调用方传 None。'''
    截止:int|None
    解决:object
    拒绝:object
    委托:object


@dataclass(frozen=True)
class 卡片快照:
    '''一张提问卡这一拍要给界面读的状态。
    状态 是投影的 open 或 continued；
    等待态 是 counting、focused、editing、waiting 或 continued；
    通道 是 waterfall、rpc 或 none，none 时还不能提交；
    倒计时 缺席表示这次请求没带时限。'''
    状态:str
    等待态:str
    倒计时:'倒计时|None'
    通道:str
    已关:bool


已移除卡片=卡片快照(
    状态='open',等待态='counting',倒计时=None,通道='none',已关=True)


def 选项份额(选项:提问选项)->dict:
    '把一个选项还原成线协议 dict。说明缺席时不写这个键'
    份额={'label':选项.标签}
    if 选项.说明 is not None:
        份额['description']=选项.说明
    return 份额


@dataclass(frozen=True)
class 计划审阅:
    '''一张计划审阅卡要的全部东西。
    拒绝 缺席时没有第二个决定可画；调用标识 缺席时这张卡不是由工具调用打开的。'''
    编号:str
    问题:str
    计划:str
    同意:提问选项
    拒绝:提问选项|None=None
    调用标识:str|None=None

    def 作槽份额(自身)->dict:
        '交给 conversation.plan-review.actions 的跨包 dict，键与线协议一致'
        份额={
            'id':自身.编号,
            'question':自身.问题,
            'plan':自身.计划,
            'approve':选项份额(自身.同意),
        }
        if 自身.调用标识 is not None:
            份额['callId']=自身.调用标识
        if 自身.拒绝 is not None:
            份额['decline']=选项份额(自身.拒绝)
        return 份额


def 读选项(值:object)->提问选项:
    '''一个选项只在这里读一次。
    值不是 dict 时抛 TypeError；label 缺了就是 KeyError。
    description 缺席或为 None 时没有。'''
    if type(值) is not dict:
        raise TypeError('提问选项必须是 dict')
    return 提问选项(标签=值['label'],说明=值.get('description'))


def 读问题(值:object)->提问问题:
    '''一道提问只在这里读一次。
    值不是 dict 时抛 TypeError；id 与 question 缺了就是 KeyError。
    options 缺席或为 None 时是空元；header、detail、intent 缺席或为 None 时没有；
    multiSelect 缺席按单选。'''
    if type(值) is not dict:
        raise TypeError('提问必须是 dict')
    原始选项=值.get('options')
    选项=() if 原始选项 is None else tuple(读选项(项) for 项 in 原始选项)
    return 提问问题(
        编号=值['id'],题干=值['question'],
        眉题=值.get('header'),细节=值.get('detail'),
        选项=选项,多选=值.get('multiSelect') is True,意图=值.get('intent'))


def 读答案(值:object)->提问答案:
    '''一条作答记录只在这里读一次。
    值不是 dict 时抛 TypeError；id 与 selected 缺了就是 KeyError。
    selected 里不是字符串的项丢掉；custom 缺席或不是字符串时按空串。'''
    if type(值) is not dict:
        raise TypeError('提问答案必须是 dict')
    选择=[]
    for 项 in 值['selected']:
        if type(项) is str:
            选择.append(项)
    自定义=''
    if 'custom' in 值 and type(值['custom']) is str:
        自定义=值['custom']
    return 提问答案(编号=值['id'],选择=tuple(选择),自定义=自定义)


def 计划审阅于(问题列表:tuple)->计划审阅|None:
    '''收成一张计划审阅。不符合就返回 None，交给通用提问。
    只认单题、带细节、意图是 dict 且 kind 为 plan-review、非多选，
    且选项不超过两个、至少有一个选项的标签等于 intent.approve。'''
    if len(问题列表)!=1:
        return None
    问题=问题列表[0]
    意图=问题.意图
    if 意图 is None or 'kind' not in 意图 or 意图['kind']!='plan-review':
        return None
    if 问题.细节 is None or 问题.多选:
        return None
    if len(问题.选项)>2:
        return None
    批准标签=None
    if 'approve' in 意图:
        批准标签=意图['approve']
    同意=None
    拒绝=None
    for 选项 in 问题.选项:
        if 批准标签 is not None and 选项.标签==批准标签:
            if 同意 is None:
                同意=选项
        elif 拒绝 is None:
            拒绝=选项
    if 同意 is None:
        return None
    调用标识=意图.get('callId')
    return 计划审阅(
        编号=问题.编号,问题=问题.题干,计划=问题.细节,
        同意=同意,拒绝=拒绝,调用标识=调用标识)


class 待答提问:
    '一张可作答的卡片。kind、key、sessionId 给会话待处理交互用'
    def __init__(自身,上下文:上下文,会话标识:object,问题列表:object,调用标识:object=None,同胞:可调用|None=None,审阅答案:object=None):
        '''记下上下文、会话、问题和调用。没带调用标识就另给一个不会撞上的键。
        问题列表与审阅答案都只在这里读一次。'''
        #问题、调用和呈现先落定
        global 下一提问键
        自身.上下文=上下文#变化广播
        自身.sessionId=会话标识#所属会话
        自身.questions=tuple([读问题(项) for 项 in 问题列表])#整批问题
        自身.kind='question' if 计划审阅于(自身.questions) is None else 'plan-review'#呈现判别
        自身.callId=调用标识#工具调用；没有则为 None
        自身.review=None#已结算的答案；活卡片没有
        if 审阅答案 is not None:
            自身.review=tuple([读答案(项) for 项 in 审阅答案])
        自身.dismissal='cancel' if 调用标识 is None else 'hide'#关掉面板时做什么
        自身._状态='open'#投影状态
        自身._瀑布=None#当前瀑布通道
        自身._远程=None#继续之后的远程通道
        自身._座位=None#作曲座位
        自身._计时等待=False#这次请求带了截止时间
        自身._定时=None#倒计时句柄
        自身._截止=None#正在走的截止时刻
        自身._剩余毫秒=None#暂停下来的剩余
        自身._聚焦=False#焦点按住了倒计时
        自身._已动=False#已经改过草稿
        自身._按住=False#用户选择慢慢回答
        自身._已关=False#已经从登记表拿掉
        自身._同胞=同胞#这一会话还活着的键

        #没点名就发一个新键，否则按调用对齐
        if 调用标识 is None:#宿主没点名
            下一提问键+=1#下一张用新序号
            自身.key='question:'+取无名前缀()+':'+str(下一提问键)#不会复用旧草稿
        else:#按调用对齐
            自身.key=待答提问.键于(会话标识,调用标识)#渲染键
        自身._快照=自身._计算快照()#第一份快照

    @staticmethod
    def 键于(会话标识:object,调用标识:object)->str:
        '工具调用的卡片键。宿主请求和投影用同一串'
        return 'question:'+str(会话标识)+':'+str(调用标识)#渲染键

    def 活键(自身)->list:
        '这一会话还要留着的草稿键，包含自己'
        if 自身._同胞 is None:#没有同胞表
            return [自身.key]#只留自己
        return 自身._同胞()#登记表里的键

    def 订(自身,监听:可调用)->object:
        '快照变了就通知。卡片之间共用一条广播'
        def 变化(*_忽略:object):
            '广播不带载荷，转成无参回调'
            监听()
        return 自身.上下文.监听('user-questions/card-changed',变化)

    def 读快照(自身)->卡片快照:
        '当前稳定快照。没变之前是同一份'
        return 自身._快照#快照

    def _计算快照(自身)->卡片快照:
        '按现在的通道、等待和关闭状态做一份快照'
        #通道：瀑布优先，继续之后才走远程
        if 自身._瀑布 is not None:#瀑布还在
            通道='waterfall'#走瀑布
        elif 自身._状态=='continued' and 自身._远程 is not None:#已经继续且有远程
            通道='rpc'#走远程
        else:#还不能提交
            通道='none'#没有通道

        #等待态：继续、按住、改过、焦点，否则倒计时
        if 自身._状态=='continued':#工作已继续
            等待态='continued'#仍可回答
        elif 自身._按住:#用户要求一直等
            等待态='waiting'#不倒计时
        elif 自身._已动:#已经改过
            等待态='editing'#编辑冻结
        elif 自身._聚焦:#焦点按住
            等待态='focused'#焦点冻结
        else:#还在走
            等待态='counting'#倒计时
        倒计时项=None#没时限
        if 自身._计时等待:#带了时限
            if 自身._截止 is None:#暂停着
                剩余=0 if 自身._剩余毫秒 is None else 自身._剩余毫秒#停住的剩余
            else:#正在走
                剩余=自身._截止-现在()#还剩
                if 剩余<0:#不能为负
                    剩余=0#到点
            倒计时项=倒计时(剩余毫秒=剩余,在走=自身._截止 is not None)#这一拍
        return 卡片快照(
            状态=自身._状态,
            等待态=等待态,
            倒计时=倒计时项,
            通道=通道,
            已关=自身._已关,
        )

    def _发布(自身):
        '换一份快照，重排倒计时，再广播'
        自身._快照=自身._计算快照()#新快照
        自身._重排()#定时器
        自身.上下文.广播('user-questions/card-changed')

    def _重排(自身):
        '有截止时间且还没关就每秒走一格。藏起面板也继续走'
        要=自身._截止 is not None and not 自身._已关#需要定时器
        if 要==(自身._定时 is not None):#已经是这个状态
            return#不动
        if not 要:#停掉
            自身._定时()#取消
            自身._定时=None#记下
            return
        def 下一拍():
            '走一格，还该走就续上下一拍'
            自身._定时=None
            if 自身._截止 is None or 自身._已关:
                return
            自身._滴答()
            if 自身._截止 is not None and not 自身._已关 and 自身._定时 is None:
                自身._定时=线程调度器.排期(1000,下一拍)
        自身._定时=线程调度器.排期(1000,下一拍)#每秒

    def _滴答(自身):
        '截止时间到了就超时，否则只刷新剩余'
        截止=自身._截止#当前截止
        if 截止 is None:#定时器已经不该走
            return#停
        if 现在()>=截止:#到点
            自身.超时()#结算超时
            return
        自身._发布()#刷新剩余

    def 接上瀑布(自身,通道:瀑布通道):
        '接上这一次转发来的瀑布。焦点或编辑会先把倒计时按住'
        自身._瀑布=通道#通道
        自身._计时等待=通道.截止 is not None#是否计时
        if not 自身._按住 and not 自身._已动:#还没被按住
            自身._截止=通道.截止#开始走
            if 自身._聚焦 and 通道.截止 is not None:#焦点先到了
                剩余=通道.截止-现在()#还剩
                if 剩余<0:#不能为负
                    剩余=0#到点
                自身._剩余毫秒=剩余#按住
                自身._截止=None#先不走
        自身._发布()#通知

    def 拆下瀑布(自身,通道:瀑布通道):
        '这条瀑布已经结算或取消。卡片还留着'
        if 自身._瀑布 is not 通道:#不是这一条
            return#不动
        自身._瀑布=None#摘掉
        自身._计时等待=False#不再计时
        自身._截止=None#清掉截止
        自身._发布()#通知

    def 有瀑布(自身)->bool:
        '宿主这次请求还接在卡片上'
        return 自身._瀑布 is not None#还在

    def 接上远程(自身,通道:dict):
        '问题已经继续之后，用远程把答案送回去'
        自身._远程=通道#通道
        自身._发布()#通知

    def 接上座位(自身,座位:dict):
        '记下这块面板怎么从作曲座位撤下'
        自身._座位=座位#座位

    def 设状态(自身,状态:str):
        '抄投影行的 open 或 continued'
        if 自身._状态==状态:#没变
            return#不动
        自身._状态=状态#记下
        自身._发布()#通知

    def 慢慢答(自身):
        '停掉倒计时，之后一直等'
        if 自身._按住:#已经停了
            return#不动
        自身._按住=True#一直等
        自身._聚焦=False#不再算焦点
        自身._剩余毫秒=None#不恢复
        自身._截止=None#停表
        自身._发布()#通知

    def 按住焦点(自身,时刻:int|None=None):
        '焦点先到时把还没改过的倒计时按住'
        if 自身._按住 or 自身._已动 or 自身._聚焦:#已经按住或改过
            return#不动
        if 时刻 is None:#没给时刻
            时刻=现在()#现在
        if 自身._截止 is None:#没有正在走的表
            自身._剩余毫秒=None#无剩余
        else:#按住当前剩余
            剩余=自身._截止-时刻#还剩
            if 剩余<0:#不能为负
                剩余=0#到点
            自身._剩余毫秒=剩余#记下
        自身._截止=None#先停
        自身._聚焦=True#焦点按住
        自身._发布()#通知

    def 放开焦点(自身,时刻:int|None=None):
        '焦点离开后，把按住的剩余重新走起来'
        if not 自身._聚焦:#没按住
            return#不动
        if 时刻 is None:#没给时刻
            时刻=现在()#现在
        自身._聚焦=False#放开
        if 自身._计时等待 and 自身._剩余毫秒 is not None:#还有剩余
            自身._截止=时刻+自身._剩余毫秒#重新走
        else:#没有可恢复的剩余
            自身._截止=None#不走
        自身._剩余毫秒=None#已放回截止
        自身._发布()#通知

    def 开始编辑(自身,时刻:int|None=None):
        '第一次改草稿后不再用前台截止时间'
        if 自身._按住 or 自身._已动:#已经停过或改过
            return#不动
        if 时刻 is None:#没给时刻
            时刻=现在()#现在
        if 自身._剩余毫秒 is None and 自身._截止 is not None:#还在走
            剩余=自身._截止-时刻#还剩
            if 剩余<0:#不能为负
                剩余=0#到点
            自身._剩余毫秒=剩余#留下
        自身._已动=True#已经编辑
        自身._聚焦=False#不再算焦点
        自身._截止=None#停表
        自身._发布()#通知

    def 超时(自身):
        '本地倒计时到零。瀑布用超时拒绝，卡片还留着'
        if 自身._按住 or 自身._已动 or 自身._聚焦:#被按住了
            return#不超时
        通道=自身._瀑布#当前瀑布
        if 通道 is None:#没有瀑布
            return#不拒绝
        自身._瀑布=None#先摘掉
        自身._计时等待=False#不再计时
        自身._截止=None#清掉
        通道.拒绝(提问已超时)#超时
        自身._发布()#通知

    def 委托(自身):
        '把还活着的瀑布交给下一环'
        if 自身._瀑布 is not None:#还有瀑布
            自身._瀑布.委托()#交给下一环

    def 关闭(自身):
        '从登记表拿掉。挂着的撰写器会清掉草稿'
        if 自身._已关:#已经关了
            return#不动
        自身._已关=True#记下
        自身._发布()#通知

    def 作答(自身,答案:dict):
        '整批答案走瀑布；已经继续则走远程'
        瀑布=自身._瀑布#当前瀑布
        if 瀑布 is not None:#还在瀑布上
            def 写入():
                '把整批答案交给瀑布'
                瀑布.解决(答案)#解决
            结算撰写(写入,'pending question settlement failed')#只结算一次
            return
        远程=自身._远程#远程通道
        if 自身._状态=='continued' and 远程 is not None:#已经继续
            接受=远程['作答'](答案)#送出
            if 接受 is not True:#已经不能回答
                raise 用户提问错误('this question is no longer answerable')#拒绝
            return
        raise 用户提问错误('no channel accepts an answer yet')#还没有通道

    def 收起(自身):
        '带调用标识的只离开座位。没点名的则取消这次请求'
        if 自身.dismissal=='hide':#还能从工具调用打开
            def 隐藏():
                '从作曲座位撤下面板'
                if 自身._座位 is not None:#有座位
                    自身._座位['隐藏']()#撤下
            结算撰写(隐藏,'pending question hide failed')#只撤一次
            return
        瀑布=自身._瀑布#当前瀑布
        if 瀑布 is None:#不能取消
            raise 用户提问错误('no channel accepts a cancellation yet')#还没有通道
        def 取消():
            '用取消拒绝瀑布'
            瀑布.拒绝(提问已取消)#取消
        结算撰写(取消,'pending question cancellation failed')#只取消一次
