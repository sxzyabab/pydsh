'''可替换 PTY 后端与精确智能体会话的进程内注册表。'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from collections.abc import Callable as 可调用
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from ...依赖.工具 import 聚合错误,获取内部数据,设置内部数据
lazy from . import 异常
lazy from .异常 import (
    终端后端清理错误,
    终端错误,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '终端会话服务','终端错误','终端后端清理错误','终端会话标识工具',
    '搭建请求','后端搭建规格','发送请求','读取请求','读取结果','发送读取','发送结果',
    '终端状态','会话快照','搭建结果',
]


class 终端会话标识工具:
    '把注册表签发的字符串打成 TerminalSessionId'

    @staticmethod
    def 终端会话标识(标识文本:str)->str:
        '把注册表签发的字符串打成 TerminalSessionId'
        return 标识文本


@数据类(frozen=True)
class 终端状态:
    '顶层进程是在跑还是已退出。running 不带退出码和信号'
    种类:str
    退出码:object=None
    信号:object=None

    def 转字典(自身)->dict:
        '写成工具线协议。running 不带退出字段'
        if 自身.种类=='running':
            return {'kind':'running'}
        return {'kind':自身.种类,'exitCode':自身.退出码,'signal':自身.信号}


@数据类(frozen=True)
class 搭建请求:
    '创建一次所有者作用域会话的请求'
    类型:str
    名称:str|None=None
    工作目录:str|None=None

    @classmethod
    def 从原始(类,数据:object)->搭建请求:
        '从工具线协议字典读出搭建请求'
        if type(数据) is not dict:
            raise 终端错误('PTY 搭建请求必须是对象')
        if 'type' not in 数据 or not isinstance(数据['type'],str) or len(数据['type'])==0:
            raise 终端错误('PTY 后端类型不得为空')
        名称=None
        if 'name' in 数据 and 数据['name'] is not None:
            名称=数据['name']
        工作目录=None
        if 'cwd' in 数据 and 数据['cwd'] is not None:
            工作目录=数据['cwd']
        return 类(数据['type'],名称,工作目录)


@数据类(frozen=True)
class 后端搭建规格:
    '注册表交给后端的已编号搭建规格'
    会话标识:str
    所有者:object
    类型:str
    名称:str|None=None
    工作目录:str|None=None


@数据类(frozen=True)
class 发送请求:
    '一次按行交互的写入'
    文本:str
    提交:bool

    @classmethod
    def 从原始(类,数据:object)->发送请求:
        '从工具线协议字典读出发送请求'
        if type(数据) is not dict:
            raise 终端错误('PTY 发送请求必须是对象')
        if 'text' not in 数据 or not isinstance(数据['text'],str):
            raise 终端错误('PTY 发送请求需要文本')
        提交=True
        if 'submit' in 数据 and 数据['submit'] is not None:
            提交=数据['submit']
        if type(提交) is not bool:
            raise 终端错误('PTY 发送请求的提交标记必须是布尔')
        return 类(数据['text'],提交)


@数据类(frozen=True)
class 读取请求:
    '一页回滚的偏移与行数。缺席时由后端用默认值'
    偏移:int|None=None
    行数:int|None=None

    @classmethod
    def 从原始(类,数据:object)->读取请求:
        '从工具线协议字典读出读取请求'
        if 数据 is None:
            return 类()
        if type(数据) is not dict:
            raise 终端错误('PTY 读取请求必须是对象')
        偏移=None
        if 'offset' in 数据 and 数据['offset'] is not None:
            偏移=数据['offset']
        行数=None
        if 'count' in 数据 and 数据['count'] is not None:
            行数=数据['count']
        return 类(偏移,行数)


@数据类(frozen=True)
class 读取结果:
    '一页有界回滚'
    文本:str
    总行数:int
    起始行:int
    结束行:int
    已截断:bool

    def 转字典(自身)->dict:
        '写成工具线协议'
        return {
            'text':自身.文本,
            'totalLines':自身.总行数,
            'lineBegin':自身.起始行,
            'lineEnd':自身.结束行,
            'truncated':自身.已截断,
        }


@数据类(frozen=True)
class 发送读取:
    '一次发送自上次读取以来的增量'
    增量:str
    已截断:bool

    def 转字典(自身)->dict:
        '写成工具线协议'
        return {'delta':自身.增量,'truncated':自身.已截断}


@数据类(frozen=True)
class 发送结果:
    '一次发送结算后的视口与等待原因'
    视口:str
    等待原因:str
    会话状态:终端状态
    已截断:bool

    def 转字典(自身)->dict:
        '写成工具线协议'
        return {
            'viewport':自身.视口,
            'waitReason':自身.等待原因,
            'sessionStatus':自身.会话状态.转字典(),
            'truncated':自身.已截断,
        }


@数据类(frozen=True)
class 会话快照:
    '所有者可见的一台已发布会话'
    会话标识:str
    类型:str
    状态:终端状态
    名称:str|None=None
    进程号:int|None=None

    def 转字典(自身)->dict:
        '写成工具线协议。缺席的名称与进程号省略'
        结果={'sessionId':自身.会话标识,'type':自身.类型,'status':自身.状态.转字典()}
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.进程号 is not None:
            结果['pid']=自身.进程号
        return 结果


@数据类(frozen=True)
class 搭建结果:
    '发布成功后的快照加上开机输出'
    会话标识:str
    类型:str
    状态:终端状态
    开机信息:str
    名称:str|None=None
    进程号:int|None=None

    def 转字典(自身)->dict:
        '写成工具线协议'
        结果={
            'sessionId':自身.会话标识,
            'type':自身.类型,
            'status':自身.状态.转字典(),
            'motd':自身.开机信息,
        }
        if 自身.名称 is not None:
            结果['name']=自身.名称
        if 自身.进程号 is not None:
            结果['pid']=自身.进程号
        return 结果


class 会话记录:
    '注册表里一台已发布会话'
    def __init__(自身,标识:str,所有者:object,名称:str|None,类型:str,会话:object):
        '记下身份、所有者与后端会话'
        自身.标识=标识
        自身.所有者=所有者
        自身.名称=名称
        自身.类型=类型
        自身.会话=会话
        自身.活动=None
        自身.关闭中=None
        自身.关闭错误=None


class 未发布搭建:
    '一次还没发布的搭建'
    def __init__(自身,所有者:object,结算:object):
        '记下所有者与结算事件'
        自身.所有者=所有者
        自身.结算=结算
        自身.清理失败=None


class 搭建预留:
    '一次未发布搭建的释放柄'
    def __init__(自身,释放:可调用):
        '释放时传入清理失败或 None'
        自身.释放=释放


def 后台清除发送槽(记录:会话记录,操作:object):
    '发送结束后清掉活动槽：成败都清'
    def 清发送槽():
        '发送结算后清槽，只为清槽所以不看成败'
        操作.done.wait()
        #后来的发送已经占上槽时，这次结束不能清掉它
        if 记录.活动 is 操作:
            记录.活动=None
    threading.Thread(target=清发送槽,daemon=True).start()


def 空释放名():
    '无名则无需释放'
    return


class 终端会话服务(服务):
    '可替换 PTY 后端与精确智能体会话的进程内注册表'
    可选依赖=['agents']
    def __init__(自身,上下文:上下文):
        '以 terminals 名注册服务，并在作用域拆除时清理全部 PTY'
        super().__init__(上下文,'terminals')
        自身.后端表={}
        自身.会话表={}
        #预留名、未发布搭建、所有者清理随作用域拆除摘掉
        自身.预留名表={}
        自身.未发布搭建表={}
        自身.所有者清理={}
        自身.下一序号=0
        自身.拆除中=False
        def 拆除体()->可调用:
            '登记服务拆除'
            def 拆除():
                '清理全部 PTY。关闭失败仍清空注册表后再抛'
                return 自身.拆除全部()
            return 拆除
        上下文.副作用(拆除体,'pty teardown')

    def 登记后端(自身,后端:object)->可调用:
        '在本 effect 作用域登记一种后端类型。类型非空且唯一；返回只撤掉这一次贡献的拆除器'
        类型=后端.type
        if 类型 is None or len(类型)==0:
            raise 终端错误('pty 后端类型不得为空')
        if 类型 in 自身.后端表:
            raise 终端错误(f'名为「{类型}」的 PTY 后端已登记')
        def 挂上()->可调用:
            '写入注册表并在拆除时删除'
            自身.后端表[类型]=后端
            def 撤贡献():
                '仍是自己才删'
                if 类型 in 自身.后端表 and 自身.后端表[类型] is 后端:
                    自身.后端表.pop(类型,None)
            return 撤贡献
        释放=自身.ctx.副作用(挂上,'pty.registerBackend()')
        def 同步拆除():
            '丢掉 effect 返回值的同步拆除'
            释放()
        return 同步拆除

    def 列出后端(自身)->list:
        '按登记顺序列出已注册后端类型，返回新的类型名数组'
        return list(自身.后端表.keys())

    def 搭建(自身,所有者:object,请求:搭建请求)->搭建结果:
        '后端搭建成功后创建并发布会话，返回带开机信息的快照。失败时回滚关闭后再抛出'
        自身.断言可用()
        自身.确保所有者清理(所有者)
        类型=请求.类型
        后端=自身.后端表[类型] if 类型 in 自身.后端表 else None
        if 后端 is None:
            raise 终端错误(f'没有为「{类型}」登记的 PTY 后端')
        名称=请求.名称
        if 名称 is not None and len(名称)==0:
            raise 终端错误('PTY 会话名不得为空')
        释放名=自身.预留名称(所有者,名称)
        搭建预留柄=自身.预留搭建(所有者)
        自身.下一序号=自身.下一序号+1
        会话标识=终端会话标识工具.终端会话标识('pty-'+str(自身.下一序号))
        会话=None
        清理失败=None
        #名字占住之后才交给后端；发布前服务或所有者已失效就拒绝
        try:
            规格=后端搭建规格(会话标识,所有者,类型,名称,请求.工作目录)
            会话=后端.搭建(规格)
            if 自身.拆除中:
                raise 终端错误('PTY 服务正在拆除')
            if not 自身.是否在场所有者(所有者):
                raise 终端错误('PTY 所有者已不在场')
            记录=会话记录(会话标识,所有者,名称,类型,会话)
            自身.会话表[会话标识]=记录
            发布快照=自身.快照(记录,会话.motd)
        except Exception as 原失败:
            #没进注册表的会话在这里关掉；关闭再失败就和原失败一起抛出
            if isinstance(原失败,终端后端清理错误):
                清理失败=原失败.清理错误
            回滚失败=None
            if 会话 is not None and 会话标识 not in 自身.会话表:
                try:
                    会话.关闭('PTY 搭建已回滚')
                except Exception as 关闭错误:
                    回滚失败=关闭错误
            if 回滚失败 is not None:
                清理失败=回滚失败
            搭建预留柄.释放(清理失败)
            释放名()
            if 回滚失败 is not None:
                raise 聚合错误([原失败,回滚失败],'PTY 搭建与回滚均失败')
            raise
        搭建预留柄.释放(清理失败)
        释放名()
        return 发布快照

    def 有所有者活动(自身,所有者:object)->bool:
        '测试精确所有者是否有已发布会话或未发布搭建；从搭建到关闭整段为真'
        未发布=自身.未发布搭建表[所有者] if 所有者 in 自身.未发布搭建表 else None
        if 未发布 is not None and len(未发布)>0:
            return True
        for 记录 in 自身.会话表.values():
            if 记录.所有者 is 所有者:
                return True
        return False

    def 开始发送(自身,所有者:object,标识:str,请求:发送请求)->object:
        '开始一次互斥的交互发送，返回可供前台等待或登记任务的在场操作句柄'
        记录=自身.期望已拥有(所有者,标识)
        if 记录.关闭中 is not None:
            raise 终端错误(f'PTY 会话 {标识} 正在关闭')
        if 记录.活动 is not None:
            raise 终端错误(f'PTY 会话 {标识} 已有活动发送')
        操作=记录.会话.开始发送(请求)
        记录.活动=操作
        后台清除发送槽(记录,操作)
        return 操作

    def 读取回滚(自身,所有者:object,标识:str,请求:读取请求|None=None)->读取结果:
        '从一次已拥有会话读取一页有界回滚'
        if 请求 is None:
            请求=读取请求()
        return 自身.期望已拥有(所有者,标识).会话.读取回滚(请求)

    def 关闭(自身,所有者:object,标识:str,原因:str='model request')->bool:
        '关闭一次已拥有会话，后端静止后移除。新关闭返回真，同一关闭已在进行中返回假。失败则抛出'
        记录=自身.期望已拥有(所有者,标识)
        进行中的关闭=记录.关闭中
        if 进行中的关闭 is not None:
            进行中的关闭.wait()
            if 记录.关闭错误 is not None:
                raise 记录.关闭错误
            return False
        关闭事件=threading.Event()
        记录.关闭错误=None
        记录.关闭中=关闭事件
        try:
            记录.会话.关闭(原因)
        except BaseException as 错误:
            #失败留给正在等这次关闭的人，并撤掉栅栏让他们醒来
            记录.关闭错误=错误
            记录.关闭中=None
            关闭事件.set()
            raise
        自身.会话表.pop(标识,None)
        关闭事件.set()
        return True

    def 列出(自身,所有者:object)->list:
        '列出恰好一个所有者的新快照，按发布顺序'
        结果=[]
        for 记录 in 自身.会话表.values():
            if 记录.所有者 is 所有者:
                结果.append(自身.快照(记录))
        return 结果

    def 断言可用(自身):
        '服务拆除中则拒绝'
        if 自身.拆除中:
            raise 终端错误('PTY 服务正在拆除')

    def 是否在场所有者(自身,所有者:object)->bool:
        '未拆除且注册表仍是这个实例'
        if 获取内部数据(所有者,'终端.拆过的所有者',False):
            return False
        智能体注册表=自身.ctx.获取服务('agents',False)
        if 智能体注册表 is None:
            return False
        return 智能体注册表.获取(所有者.id) is 所有者

    def 确保所有者清理(自身,所有者:object):
        '经精确所有者的作用域挂接一次被等待的清理'
        if not 自身.是否在场所有者(所有者):
            raise 终端错误(f'智能体「{所有者.id}」不是已登记的 PTY 所有者')
        if 所有者 in 自身.所有者清理:
            return
        def 执行体()->可调用:
            '挂接所有者清理'
            def 拆除():
                '清掉其 PTY。无论成败都清预留名'
                设置内部数据(所有者,'终端.拆过的所有者',True)
                自身.所有者清理.pop(所有者,None)
                return 自身.拆除所属(所有者)
            return 拆除
        拆下=所有者.ctx.副作用(执行体,'pty.ownerCleanup()')
        自身.所有者清理[所有者]=拆下

    def 预留名称(自身,所有者:object,名称:str|None)->可调用:
        '预留所有者本地显示名；无名则返回空释放'
        if 名称 is None:
            return 空释放名
        for 记录 in 自身.会话表.values():
            if 记录.所有者 is 所有者 and 记录.名称==名称:
                raise 终端错误(f'PTY 会话名「{名称}」对本所有者已存在')
        if 所有者 not in 自身.预留名表:
            自身.预留名表[所有者]=set()
        预留名集=自身.预留名表[所有者]
        if 名称 in 预留名集:
            raise 终端错误(f'PTY 会话名「{名称}」正在创建')
        预留名集.add(名称)
        def 释放():
            '去掉此名；空了则摘所有者'
            预留名集.discard(名称)
            if len(预留名集)==0 and 所有者 in 自身.预留名表:
                自身.预留名表.pop(所有者,None)
        return 释放

    def 预留搭建(自身,所有者:object)->搭建预留:
        '预留一次未发布搭建，返回释放句柄'
        结算=threading.Event()
        未发布=未发布搭建(所有者,结算)
        if 所有者 not in 自身.未发布搭建表:
            自身.未发布搭建表[所有者]=[]
        自身.未发布搭建表[所有者].append(未发布)
        def 释放(清理失败:object):
            '记下清理失败；无失败则立刻摘掉；并标记已结算'
            未发布.清理失败=清理失败
            if 清理失败 is None:
                自身.摘掉未发布搭建(未发布)
            结算.set()
        return 搭建预留(释放)

    def 摘掉未发布搭建(自身,未发布:未发布搭建):
        '从预留列表摘掉一次搭建'
        所有者=未发布.所有者
        if 所有者 not in 自身.未发布搭建表:
            return
        搭建列表=自身.未发布搭建表[所有者]
        try:
            搭建列表.remove(未发布)
        except ValueError:
            return
        if len(搭建列表)==0:
            自身.未发布搭建表.pop(所有者,None)

    def 取消未发布搭建(自身,所有者:object,原因:object):
        '等指定所有者或全部所有者的未发布搭建自己结束。有清理失败则聚合抛出'
        if 所有者 is None:
            待取消=[]
            for 列表 in list(自身.未发布搭建表.values()):
                待取消.extend(list(列表))
        elif 所有者 in 自身.未发布搭建表:
            待取消=list(自身.未发布搭建表[所有者])
        else:
            待取消=[]
        for 搭建 in 待取消:
            搭建.结算.wait()
        失败列表=[]
        for 搭建 in 待取消:
            if 搭建.清理失败 is not None:
                失败列表.append(搭建.清理失败)
        for 搭建 in 待取消:
            自身.摘掉未发布搭建(搭建)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'回滚未发布 PTY 搭建失败')
        return None

    def 期望已拥有(自身,所有者:object,标识:str)->会话记录:
        '取已拥有记录；未知或他人会话则抛稳定错误'
        记录=自身.会话表[标识] if 标识 in 自身.会话表 else None
        if 记录 is None:
            raise 终端错误(f'未知 PTY 会话 {标识}')
        if 记录.所有者 is not 所有者:
            raise 终端错误(f'PTY 会话 {标识} 属于另一智能体')
        return 记录

    def 快照(自身,记录:会话记录,开机信息:str|None=None)->会话快照|搭建结果:
        '组装所有者可见快照；传入开机信息时返回创建结果'
        状态=记录.会话.状态()
        进程号=记录.会话.pid
        if 开机信息 is not None:
            return 搭建结果(记录.标识,记录.类型,状态,开机信息,记录.名称,进程号)
        return 会话快照(记录.标识,记录.类型,状态,记录.名称,进程号)

    def 取消并关闭(自身,所有者:object,取消原因:object,关闭原因:str):
        '先取消未发布搭建，再关闭已发布会话。有失败则聚合抛出'
        失败列表=[]
        try:
            自身.取消未发布搭建(所有者,取消原因)
        except BaseException as 错误:
            #取消失败也要继续关已发布会话
            失败列表.append(错误)
        记录列表=[]
        for 记录 in list(自身.会话表.values()):
            if 所有者 is None or 记录.所有者 is 所有者:
                记录列表.append(记录)
        try:
            自身.关闭记录列表(记录列表,关闭原因)
        except BaseException as 错误:
            失败列表.append(错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,'清理 PTY 生命周期失败')
        return None

    def 拆除所属(自身,所有者:object):
        '拆除一个所有者的全部 PTY。无论成败都清预留名。失败则抛出'
        try:
            自身.取消并关闭(
                所有者,
                终端错误('PTY 所有者已不在场'),
                'PTY 所有者已拆除',
            )
        finally:
            自身.预留名表.pop(所有者,None)

    def 拆除全部(自身):
        '拆除服务上的全部 PTY。关闭失败仍会清空注册表并跑所有者清理，再抛出'
        自身.拆除中=True
        try:
            自身.取消并关闭(
                None,
                终端错误('PTY 服务正在拆除'),
                'PTY 服务已拆除',
            )
        finally:
            自身.后端表.clear()
            自身.预留名表.clear()
            自身.未发布搭建表.clear()
            清理器列表=list(自身.所有者清理.values())
            自身.所有者清理.clear()
            for 清理 in 清理器列表:
                清理()

    def 关闭记录列表(自身,记录列表:list,原因:str):
        '逐个关闭记录并等到静止。有失败则聚合抛出'
        失败列表=[]
        for 记录 in 记录列表:
            try:
                自身.关闭(记录.所有者,记录.标识,原因)
            except BaseException as 错误:
                失败列表.append(错误)
        if len(失败列表)>0:
            raise 聚合错误(失败列表,f'关闭 {len(失败列表)} 个 PTY 会话失败')
        return None


default=终端会话服务
