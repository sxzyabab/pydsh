'每个会话一份模型目录。两条入口共用它'
from dataclasses import dataclass as 数据类,field as 字段
from .异常 import 模型选择错误

__all__=['目录变了','模型目录状态','模型目录存储','模型目录']


目录变了='model-selection/directory/changed'#模型目录存储每次写入后广播


@数据类
class 模型目录状态:
    '一份会话模型目录的当前快照'
    当前:object=None
    可路由:object=None
    分组:list=字段(default_factory=list)
    失败:list=字段(default_factory=list)
    状态:str='idle'
    待定:object=None
    错误:object=None
    保留力度:object=None


class 模型目录存储:
    '一份会话模型目录的唯一所有者。每次写入后广播一次'

    def __init__(自身,上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=模型目录状态()

    def 读快照(自身):
        '当前快照。两次变化之间是同一个对象'
        return 自身.状态

    def 订目录(自身,监听):
        '目录换一份就通知。广播不带载荷，监听直收'
        return 自身.上下文.监听(目录变了,监听)

    def 设(自身,快照):
        '换一份快照'
        自身.状态=快照
        自身.上下文.广播(目录变了)

    def 改(自身,函数):
        '在原快照上改，再广播'
        函数(自身.状态)
        自身.上下文.广播(目录变了)


class 模型目录:
    '共享 Host 目录和持久选定投影，经同一次 selectModel 提交'
    def __init__(自身,会话线,会话标识,可用,目录账本,投影源,是空白):
        '订上目录和投影，并立刻按它们算一版快照'
        自身.会话线=会话线
        自身.会话标识=会话标识
        自身.可用=可用
        自身.目录账本=目录账本
        自身.投影源=投影源
        自身.是空白=是空白
        自身.存储=模型目录存储(会话线.上下文)
        自身.世代=0
        自身.已拆除=False
        def 目录已发布(*_忽略):
            '共享目录换了就重算这份快照'
            自身.同步输入()
        自身.卸目录=会话线.上下文.监听(
            'model-selection/catalog/changed',目录已发布)
        自身.卸投影=自身.投影源.订(自身.同步输入)
        自身.同步输入()

    def load(自身):
        '确保共享目录已加载，并交出重算后的快照'
        自身.断言可用()
        自身.目录账本.load()
        自身.同步输入()
        return 自身.存储.读快照()

    def select(自身,选定):
        '提交完整选定。过期应答不再改存储，失败写在快照上也原样返回'
        自身.断言可用()
        自身.世代+=1
        本轮=自身.世代
        def 标选定(态):
            '标成正在选定'
            态.状态='selecting'
            态.待定=选定
            态.错误=None
        自身.存储.改(标选定)
        载荷={
            'sessionId':自身.会话标识,
            'provider':选定['provider'],
            'model':选定['model'],
        }
        if 选定.get('reasoningEffort') is not None:
            载荷['reasoningEffort']=选定['reasoningEffort']
        try:
            自身.会话线.selectModel(载荷)
            结果={'ok':True,'value':None}
        except Exception as 错误:
            if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                结果={'ok':False,'error':{'code':错误.code,'message':错误.message}}
            else:
                结果={'ok':False,'error':{'message':str(错误)}}
        if 自身.已拆除 or 本轮!=自身.世代:
            if 结果.get('ok') is True:
                return {'ok':True,'value':None}
            return 结果
        #失败把 code 和 message 写进快照。成功后再同步目录和投影
        if 结果.get('ok') is not True:
            错=结果.get('error') or {}
            文=str(错.get('code'))+': '+str(错.get('message'))
            def 写错(态):
                '标成选定失败'
                态.状态='error'
                态.待定=None
                态.错误=文
            自身.存储.改(写错)
            return 结果
        def 写好(态):
            '选定成功，清掉在飞标记'
            态.状态='ready'
            态.待定=None
            态.错误=None
        自身.存储.改(写好)
        自身.同步输入()
        return {'ok':True,'value':None}

    def resetConnected(自身):
        '作废上一代 Host 还在飞的选定，再按当前目录和投影重算'
        if 自身.已拆除:
            return
        自身.世代+=1
        def 清选定中(态):
            '选定中回到空闲'
            if 态.状态=='selecting':
                态.状态='idle'
            态.待定=None
            态.错误=None
        自身.存储.改(清选定中)
        自身.同步输入()

    def dispose(自身):
        '会话拆掉之后，迟到的应答不能再写快照'
        自身.已拆除=True
        自身.卸投影()
        自身.卸目录()

    def 断言可用(自身):
        '子智能体会话不能走模型 RPC'
        if 自身.可用() is not True:
            raise 模型选择错误('已指定地址的子会话不能选择模型')

    def 同步输入(自身):
        '按共享目录和持久投影重算这份快照'
        if 自身.已拆除:
            return
        目录态=自身.目录账本.存储.读快照()
        取投影=自身.投影源.取快照
        投影值=取投影()
        if 投影值 is None:
            投影={'lastUsed':None,'next':None}
        else:
            投影=投影值
        目录值=目录态.目录值
        打算=None
        if isinstance(投影,dict) and 投影.get('next') is not None:
            打算=投影['next']
        elif isinstance(目录值,dict):
            打算=目录值.get('default')
        推理=None if 打算 is None else 自身.目录账本.reasoningFor(打算)
        力度=None
        if isinstance(打算,dict) and 打算.get('reasoningEffort') is not None:
            力度=打算['reasoningEffort']
        elif isinstance(推理,dict):
            力度=推理.get('defaultEffort')
        留下力度=None
        if 力度 is not None:
            留下力度=力度
            if isinstance(推理,dict):
                for 级 in 推理.get('efforts') or []:
                    if 级.get('id')==力度:
                        留下力度=级.get('name')
                        break
        #目录还没就绪时先交出加载或错误，选定中的待定留着
        现态=自身.存储.读快照()
        if 目录态.状态!='ready' or 目录值 is None or 投影 is None:
            自身.存储.设(模型目录状态(
                当前=None if 目录值 is None else 现态.当前,
                可路由=None,
                分组=[] if not isinstance(目录值,dict) else 目录值.get('groups') or [],
                失败=[] if not isinstance(目录值,dict) else 目录值.get('failures') or [],
                状态='error' if 目录态.状态=='error' else 'loading',
                待定=现态.待定,
                错误=目录态.错误,
                保留力度=留下力度,
            ))
            return
        选定=投影.get('next') if 投影.get('next') is not None else 目录值.get('default')
        可路由=False
        if isinstance(选定,dict):
            for 组 in 目录值.get('groups') or []:
                if 组.get('id')!=选定.get('provider'):
                    continue
                for 模型 in 组.get('models') or []:
                    if 模型.get('id')==选定.get('model'):
                        可路由=True
        自身.存储.设(模型目录状态(
            当前=选定,
            可路由=可路由,
            分组=目录值.get('groups') or [],
            失败=目录值.get('failures') or [],
            状态='selecting' if 现态.状态=='selecting' else 'ready',
            待定=现态.待定,
            错误=None,
            保留力度=留下力度,
        ))
