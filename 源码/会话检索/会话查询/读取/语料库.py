'会话检索用的活/已持久逻辑语料解析'
import threading#并发持久检查工作线程
from dataclasses import dataclass as 数据类
from ....模型后端.llm import 结构化克隆#拆离克隆
from ....会话.会话持久化 import 会话持久化损坏错误#持久化损坏
from ..异常 import 会话持久化失败,会话已损坏,会话不存在
from .来源 import 校验会话头兼容#头兼容断言
from .冷读 import 读冷会话日志,逻辑源#句柄冷读 + 中断闭合

@数据类(frozen=True)
class 语料记录:
    '一条逻辑语料。格式状态可以显式为 null，缺键时不写回字典'
    会话头:dict
    是否活会话:bool
    已持久:bool
    格式状态:object=None
    带格式状态:bool=False

    def 成字典(自身):
        '交给别的包时按原键组回'
        结果={'header':自身.会话头,'live':自身.是否活会话,'persisted':自身.已持久}
        if 自身.带格式状态:#快照里写了这个键，包括 null
            结果['formatStatus']=自身.格式状态
        return 结果

@数据类(frozen=True)
class 投影结果:
    '一条投影的兑现或拒绝。拒绝只带 reason，兑现只带 value'
    会话号:str
    状态:str
    投影值:object=None
    原因:object=None

    def 成字典(自身):
        '交给别的包时按原键组回'
        if 自身.状态=='rejected':
            return {'sessionId':自身.会话号,'status':'rejected','reason':自身.原因}
        return {'sessionId':自身.会话号,'status':自身.状态,'value':自身.投影值.成字典()}

def 投影源(会话号,源,投影器,信号=None):
    '同步投影一条借用源'
    try:
        投影值=投影器(源)
        return 投影结果(会话号,'fulfilled',投影值)
    except Exception as 原因:
        # 投影器抛错收成 rejected，不让这一条打断整批
        return 投影结果(会话号,'rejected',None,原因)

def 源活(会话):
    '直接借用活对象的头、继承切口与事件'
    return 逻辑源(会话.header,会话.inheritedEventCount,会话.events)

def 有序结果(标识列表,解析表):
    '按输入 id 顺序取出投影结果'
    return [解析表[标识] for 标识 in 标识列表]

def 列出持久(持久化,信号=None):
    '列出持久会话头'
    try:
        选项=None if 信号 is None else {'signal':信号}
        return 持久化.列出(选项)
    except Exception as 错误:
        raise 会话持久化失败('会话持久化列表失败：'+错误消息(错误),原因=错误)

def 检查持久(持久化,会话号,信号=None):
    '冷读一条持久会话（已存 + 中断末回合内存闭合），映射查询错误'
    try:
        return 读冷会话日志(持久化,会话号,信号)
    except Exception as 错误:
        # 存储损坏单独成一类，其余冷读失败都记成持久化失败
        if isinstance(错误,会话持久化损坏错误):
            raise 会话已损坏('已存储的会话「'+str(会话号)+'」已损坏：'+错误消息(错误),原因=错误)
        raise 会话持久化失败('读取已存储的会话「'+str(会话号)+'」失败：'+错误消息(错误),原因=错误)

def 拍活快照(会话):
    '克隆活会话的头、继承切口与事件'
    return 逻辑源(
        结构化克隆(会话.header),
        会话.inheritedEventCount,
        [结构化克隆(事件) for 事件 in 会话.events],
    )

def 会话排序键(记录):
    '最新优先，其次按 id'
    会话头=记录.会话头
    return (-会话头['createdAt'],会话头['id'])

def 未找到(会话号):
    '包装会话未找到错误'
    return 会话不存在('未找到会话「'+str(会话号)+'」')

def 错误消息(错误):
    '取出可打印错误消息'
    return str(错误) if isinstance(错误,BaseException) else '未知错误'

class 会话语料库:
    '按此刻挂上的持久化服务解析优先活会话的语料'
    def __init__(自身,上下文,持久检查并发):
        '可选依赖 sessionPersistence，并记下持久检查并发'
        自身._上下文=上下文
        自身._持久化=None
        自身._持久检查并发=持久检查并发
        def 持久化安装(子上下文):
            '记下当前持久化服务并在拆除时清绑定'
            服务=子上下文.sessionPersistence
            自身._持久化=服务
            def 摘掉():
                '过期 disposer 不能清掉替换绑定'
                if 自身._持久化 is 服务:
                    自身._持久化=None
            return 摘掉
        纤程=上下文.依赖启动(['sessionPersistence'],持久化安装)
        def 创建拆除():
            '返回拆除可选持久化 fiber 的清理器'
            def 拆除纤程():
                纤程.拆除()
            return 拆除纤程
        上下文.副作用(创建拆除,'sessionQuery.optionalPersistence')

    def 列出会话(自身,信号=None):
        '列出完整逻辑语料，活会话优先，头已克隆'
        持久化=自身._持久化
        持久头列表=[] if 持久化 is None else 列出持久(持久化,信号)
        记录表={}
        for 快照 in 持久头列表:
            会话头=快照['header']
            # 键在才写入，null 也保留；没有这个键就不出现在结果里
            if 'formatStatus' in 快照:
                记录=语料记录(结构化克隆(会话头),False,True,快照['formatStatus'],True)
            else:
                记录=语料记录(结构化克隆(会话头),False,True)
            记录表[会话头['id']]=记录
        for 会话 in 自身._上下文.sessions.列出():
            标识=会话.header['id']
            耐久=记录表[标识] if 标识 in 记录表 else None
            if 耐久 is not None:
                校验会话头兼容(会话.header,耐久.会话头)
            记录表[标识]=语料记录(结构化克隆(会话.header),True,耐久 is not None,'current',True)
        return sorted(记录表.values(),key=会话排序键)

    def 加载(自身,会话号,信号=None):
        '加载一条逻辑源，优先脱离的活快照'
        活=自身._上下文.sessions.get(会话号)
        if 活 is not None:
            快照=拍活快照(活)
            return 快照
        持久化=自身._持久化
        if 持久化 is None:
            raise 未找到(会话号)
        持久头列表=列出持久(持久化,信号)
        列出快照=None
        for 快照 in 持久头列表:
            if 快照['header']['id']==会话号:
                列出快照=快照
                break
        if 列出快照 is None:
            raise 未找到(会话号)
        加载结果=检查持久(持久化,会话号,信号)
        # 冷读期间若被挂成活会话，改交活快照
        挂上=自身._上下文.sessions.get(会话号)
        if 挂上 is not None:
            快照=拍活快照(挂上)
            return 快照
        校验会话头兼容(加载结果.会话头,列出快照['header'])
        快照=逻辑源(
            结构化克隆(加载结果.会话头),
            加载结果.继承事件数,
            [结构化克隆(事件) for 事件 in 加载结果.事件],
        )
        return 快照

    def 批量投影(自身,会话号列表,投影器,信号=None):
        '从一次持久列出立刻投影去重后的逻辑源'
        标识列表=list(dict.fromkeys(会话号列表))
        # 先投影活会话；剩下的一次列出，列出失败则整批拒绝
        解析表={}
        未解析=[]
        for 标识 in 标识列表:
            会话=自身._上下文.sessions.get(标识)
            if 会话 is None:
                未解析.append(标识)
            else:
                解析表[标识]=投影源(标识,源活(会话),投影器,信号)
        if len(未解析)==0:
            return 有序结果(标识列表,解析表)
        持久化=自身._持久化
        if 持久化 is None:
            for 标识 in 未解析:
                解析表[标识]=投影结果(标识,'rejected',None,未找到(标识))
            return 有序结果(标识列表,解析表)
        try:
            持久头列表=列出持久(持久化,信号)
        except Exception as 错误:
            for 标识 in 未解析:
                解析表[标识]=投影结果(标识,'rejected',None,错误)
            return 有序结果(标识列表,解析表)
        持久索引={快照['header']['id']:快照 for 快照 in 持久头列表}
        锁=threading.Lock()
        def 解析持久(标识):
            '解析一条持久会话并投影'
            if 标识 not in 持久索引:
                挂上=自身._上下文.sessions.get(标识)
                结果=投影源(标识,源活(挂上),投影器,信号) if 挂上 is not None else 投影结果(标识,'rejected',None,未找到(标识))
                with 锁:
                    解析表[标识]=结果
                return
            列出快照=持久索引[标识]
            try:
                加载结果=检查持久(持久化,标识,信号)
                # 冷读期间挂上的改用活源；这一条失败只拒绝自己
                挂上=自身._上下文.sessions.get(标识)
                if 挂上 is not None:
                    结果=投影源(标识,源活(挂上),投影器,信号)
                else:
                    校验会话头兼容(加载结果.会话头,列出快照['header'])
                    结果=投影源(标识,加载结果,投影器,信号)
                with 锁:
                    解析表[标识]=结果
            except Exception as 错误:
                with 锁:
                    解析表[标识]=投影结果(标识,'rejected',None,错误)
        下标=0
        def 工作线程体():
            '领任务直到没有更多'
            nonlocal 下标
            while True:
                with 锁:
                    if 下标>=len(未解析):
                        return
                    标识=未解析[下标]
                    下标+=1
                解析持久(标识)
        工作线程数=min(自身._持久检查并发,len(未解析))
        if 工作线程数>0:
            线程表=[threading.Thread(target=工作线程体) for 线程序号 in range(工作线程数)]
            for 线程 in 线程表:
                线程.start()
            for 线程 in 线程表:
                线程.join()
        return 有序结果(标识列表,解析表)
