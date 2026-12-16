'把身份出现之前的事件升级成当前形态。每一步幂等，协调器读出时先跑，写路径只见当前形态。'
from ...工具.值 import 是否安全整数
from ...内核.会话 import 快照会话事件,收养会话事件
from .异常 import 持久化错误

__all__=[
    '取字段表','键恰好是','替换起点','断言受支持事件',
    '升级遗留事件','快照存储事件','收养存储事件',
]


def 断言受支持事件(事件列表,标识):
    '拒绝本构建无法回放的过时 v0 词汇事件。一遍扫完三种遗留形态'
    已退役类型={'request/header-delta','mode/set'}
    for 事件 in 事件列表:
        类型=事件['type']
        if 类型 in 已退役类型:
            raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有已不支持的旧版 {类型} 事件')
        if 类型=='request/header':
            数据=事件.get('data')
            if isinstance(数据,dict) and 数据.get('reason')=='fallback':
                raise 持久化错误(
                    f'会话 {标识!r} 在 seq {事件["seq"]} 含有已不支持的旧版 request/header 原因 "fallback"')


def 取字段表(值):
    '把值收窄成一份字段表。数组、标量与字符串都不算，普通对象的属性也算'
    if isinstance(值,dict):
        return 值
    if 值 is not None and not isinstance(值,(list,tuple,str,bytes,int,float,bool)) and hasattr(值,'__dict__'):
        return vars(值)
    return None


def 键恰好是(记录,必填,可选=None):
    '记录是否含全部必填键，且没有必填与可选之外的键'
    return set(记录)==set(必填)|set(可选 or ())


def 替换起点(事件):
    '读取替换起点，把畸形表面元数据留给会话校验器'
    操作=取字段表(事件.get('surfaceOp'))
    if 操作 is not None and 操作.get('op')=='replace' and isinstance(操作.get('startSeq'),(int,float)):
        return 操作['startSeq']
    return None


def 遗留消息标识(标识,序号):
    '为身份出现之前持久化的消息铸造稳定导入身份'
    return f'legacy-message:{标识}:{序号}'


def 迁移遗留转向事件(事件,标识):
    '把已移除的转向表面事件升级成当前的用户消息等价物'
    if 事件['type']!='steering/message':
        return 事件
    数据=取字段表(事件.get('data'))
    if 数据 is None:
        raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 steering/message')
    包装=取字段表(数据.get('message'))
    if 包装 is not None and 是否安全整数(数据.get('turn')) and 键恰好是(数据,['turn','message']):
        return dict(事件,type='user/message',data=包装)
    if (not 是否安全整数(数据.get('turn'))) or (not 键恰好是(数据,['turn','content','source'])):
        raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 steering/message')
    消息={键名:字段值 for 键名,字段值 in 数据.items() if 键名!='turn'}
    消息['id']=遗留消息标识(标识,事件['seq'])
    消息['role']='user'
    return dict(事件,type='user/message',data=消息)


def 迁移遗留回合开始事件(事件,标识):
    '在核实完整旧回合开始信封后去掉过时的 trigger'
    if 事件['type']!='turn/start':
        return 事件
    数据=取字段表(事件.get('data'))
    if 数据 is None or 'trigger' not in 数据:
        return 事件
    触发=取字段表(数据.get('trigger'))
    轮次=数据.get('turn')
    if (not 是否安全整数(轮次)) or 轮次<1 or (not 键恰好是(数据,['turn','trigger'])):
        raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/start')
    if 触发 is None or not isinstance(触发.get('kind'),str) or len(触发['kind'])==0:
        raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/start')
    return dict(事件,data={'turn':轮次})


def 迁移遗留回合结束事件(事件,标识):
    '升级过时的回合结束，同时保留最新主线信封'
    if 事件['type']!='turn/end':
        return 事件
    数据=取字段表(事件.get('data'))
    if 数据 is None:
        return 事件
    原因=取字段表(数据.get('reason'))
    轮次=数据.get('turn')
    合法=(是否安全整数(轮次) and 轮次>=1
        and 键恰好是(数据,['turn','reason'])
        and 原因 is not None and isinstance(原因.get('kind'),str))
    if not 合法:
        raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/end')
    当前原因=迁移结束原因(原因,标识,事件)
    if 当前原因 is None:
        return 事件
    return dict(事件,data=dict(数据,reason=当前原因))


def 迁移结束原因(原因,标识,事件):
    '把旧版 turn/end 原因映射成当前形态。已是当前形态或无法识别时返回 None'
    种类=原因['kind']
    if 种类 in ('completed','blocked','max-tokens','interrupted'):
        if not 键恰好是(原因,['kind']):
            raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/end')
        return None
    if 种类=='aborted':
        if 'reason' in 原因:
            return None
        if not 键恰好是(原因,['kind']):
            raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/end')
        return {'kind':'aborted','reason':{'kind':'legacy'}}
    if 种类=='disposed':
        if not 键恰好是(原因,['kind']):
            raise 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/end')
        return {'kind':'aborted','reason':{'kind':'disposed'}}
    if 种类=='error':
        return 迁移错误原因(原因,标识,事件)
    return None


def 迁移错误原因(原因,标识,事件):
    '把旧版 error 原因从内联字段升到 error 对象'
    if 'error' in 原因:
        return None
    def 畸形():
        '同一条畸形拒绝，五处共用'
        return 持久化错误(f'会话 {标识!r} 在 seq {事件["seq"]} 含有畸形的 react 循环前 turn/end')
    步骤=原因.get('step')
    if (not 是否安全整数(步骤)) or 步骤<0:
        raise 畸形()
    失败=取字段表(原因.get('failure'))
    if 失败 is not None and 键恰好是(原因,['kind','step','failure']):
        合格=(键恰好是(失败,['message','code'],['status','providerRetryAfterMs','requestId'])
            and isinstance(失败.get('message'),str)
            and isinstance(失败.get('code'),str)
            and ('status' not in 失败 or isinstance(失败['status'],(int,float)))
            and ('providerRetryAfterMs' not in 失败 or isinstance(失败['providerRetryAfterMs'],(int,float)))
            and ('requestId' not in 失败 or isinstance(失败['requestId'],str)))
        if 合格:
            return {'kind':'error','error':失败}
    消息键=['kind','step','message'] if 'code' not in 原因 else ['kind','step','message','code']
    if (not 键恰好是(原因,消息键)) or (not isinstance(原因.get('message'),str)):
        raise 畸形()
    if 'code' in 原因 and not isinstance(原因['code'],str):
        raise 畸形()
    码=原因['code'] if isinstance(原因.get('code'),str) else 'UNKNOWN'
    return {'kind':'error','error':{'message':原因['message'],'code':码}}


def 迁移遗留消息事件(事件,标识,消息标识表):
    '把一条身份出现前的消息事件升级成当前包装形态'
    数据=取字段表(事件.get('data'))
    if 数据 is None:
        return 事件
    类型=事件['type']
    if 类型=='user/message':
        已当前=('id' in 数据) or ('role' in 数据) or ('message' in 数据)
        if 已当前 or ('content' not in 数据) or ('source' not in 数据):
            return 事件
        新数据=dict(数据,id=遗留消息标识(标识,事件['seq']),role='user')
        return dict(事件,data=新数据)
    if 类型=='assistant/message':
        return 迁移旧助手消息(事件,数据,标识)
    if 类型=='tool/result':
        return 迁移旧工具结果(事件,数据,标识,消息标识表)
    return 事件


def 迁移旧助手消息(事件,数据,标识):
    '旧助手消息把 content 与 provenance 摆在载荷顶层，新形态收进 message'
    if ('message' in 数据) or ('content' not in 数据) or ('provenance' not in 数据):
        return 事件
    来源=dict(取字段表(数据['provenance']) or {})
    来源['kind']='model'
    其余={键名:字段值 for 键名,字段值 in 数据.items() if 键名 not in ('content','provenance')}
    其余['message']={
        'id':遗留消息标识(标识,事件['seq']),
        'role':'assistant',
        'content':数据['content'],
        'source':来源,
    }
    return dict(事件,data=其余)


def 迁移旧工具结果(事件,数据,标识,消息标识表):
    '旧工具结果把 callId/content/isError 摆在载荷顶层，新形态收进 message'
    if ('message' in 数据) or ('callId' not in 数据) or ('content' not in 数据) or ('isError' not in 数据):
        return 事件
    调用标识=数据['callId']
    继承起点=替换起点(事件)
    消息标识值=遗留消息标识(标识,事件['seq']) if 继承起点 is None else 消息标识表.get(继承起点)
    其余={键名:字段值 for 键名,字段值 in 数据.items() if 键名 not in ('callId','content','isError')}
    其余['message']={
        'id':消息标识值,
        'role':'user',
        'content':[{
            'type':'tool-result',
            'toolCallId':调用标识,
            'content':数据['content'],
            'isError':数据['isError'],
        }],
        'source':{'kind':'tool','callId':调用标识},
    }
    return dict(事件,data=其余)


def 快照存储事件(事件列表,标识):
    '把存储事件物化为已升级、已校验、消息不可变的快照'
    断言受支持事件(事件列表,标识)
    消息标识表={}
    结果=[]
    for 事件 in 事件列表:
        快照=快照会话事件(升级遗留事件(事件,标识,消息标识表))
        消息标识值=事件消息标识(快照)
        if 消息标识值 is not None:
            消息标识表[快照['seq']]=消息标识值
        结果.append(快照)
    return 结果


def 收养存储事件(事件列表,标识):
    '升级并校验一份独占拥有的后端结果，就地改写同一数组'
    断言受支持事件(事件列表,标识)
    消息标识表={}
    for 下标,事件 in enumerate(事件列表):
        收养后事件=收养会话事件(升级遗留事件(事件,标识,消息标识表))
        事件列表[下标]=收养后事件
        消息标识值=事件消息标识(收养后事件)
        if 消息标识值 is not None:
            消息标识表[收养后事件['seq']]=消息标识值
    return 事件列表


def 事件消息标识(事件):
    '读取一条已校验当前事件所携带的已标识消息'
    数据=取字段表(事件.get('data'))
    消息=数据 if 事件['type']=='user/message' else 取字段表(None if 数据 is None else 数据.get('message'))
    if 消息 is not None and isinstance(消息.get('id'),str):
        return 消息['id']
    return None


def 升级遗留事件(事件,标识,消息标识表):
    '把一条可能是旧格式的事件升级到当前形态。四步各自幂等，已升级的会原样通过'
    升级后开始事件=迁移遗留回合开始事件(事件,标识)
    升级后结束事件=迁移遗留回合结束事件(升级后开始事件,标识)
    升级后转向事件=迁移遗留转向事件(升级后结束事件,标识)
    return 迁移遗留消息事件(升级后转向事件,标识,消息标识表)
