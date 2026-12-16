'会话日志里的时间线记录。这些字典跨过会话投影，按线路读写，不改成对象'
from ..异常 import 记录无效
from .记录 import _必须文本,_数,_非负整数
from .校验任务 import 校验树,校验树标识,校验回执
from .校验批注 import 校验批注
from .校验报告 import 校验报告,校验活动
from .校验记录 import 校验导入记录,校验导入续作

__all__=['校验视图','校验状态']


def 校验视图(值):
    '发给界面的时间线视图'
    #必须是对象；任务树每一棵都过树校验
    if not isinstance(值,dict):
        raise 记录无效('视图必须是对象')
    树表=[]
    批注表=[]
    报告表=[]
    if not isinstance(值.get('trees'),list):
        raise 记录无效('视图缺少任务树')
    for 项 in 值['trees']:
        树表.append(校验树(项))
    #讨论缺了当空列表；报告必须有，逐份校验
    批注源=值['annotations'] if 'annotations' in 值 else []
    if not isinstance(批注源,list):
        raise 记录无效('讨论必须是列表')
    for 项 in 批注源:
        批注表.append(校验批注(项))
    if not isinstance(值.get('reports'),list):
        raise 记录无效('视图缺少报告')
    for 项 in 值['reports']:
        报告表.append(校验报告(项))
    #当前树和错误可以空，写了就要是标识或字符串
    活动树=值.get('activeTreeId')
    if 活动树 is not None:
        活动树=校验树标识(活动树)
    错误=值.get('error')
    if 错误 is not None and not isinstance(错误,str):
        raise 记录无效('视图错误必须是字符串或空')
    return {
        'trees':树表,
        'annotations':批注表,
        'activeTreeId':活动树,
        'reports':报告表,
        'error':错误,
    }


def 校验状态(值):
    '投影恢复状态。视图同时是发给界面的那一份'
    #必须是对象；调用最多 64 条，每条带树和可选回执
    if not isinstance(值,dict):
        raise 记录无效('时间线状态必须是对象')
    调用表=[]
    调用源=值['calls'] if 'calls' in 值 else []
    if not isinstance(调用源,list) or len(调用源)>64:
        raise 记录无效('调用表超出 64')
    for 项 in 调用源:
        调用表.append(_校验调用(项))
    #预备导入、是否已有轮次、是否还在等切断，缺省按否
    预备=值.get('preparedImport')
    if 预备 is not None:
        预备=校验导入记录(预备)
    有轮次=值['hasTurn'] if 'hasTurn' in 值 else False
    if 有轮次 is not True and 有轮次 is not False:
        raise 记录无效('hasTurn 必须是布尔')
    等待切断=值['awaitingSeed'] if 'awaitingSeed' in 值 else False
    if 等待切断 is not True and 等待切断 is not False:
        raise 记录无效('awaitingSeed 必须是布尔')
    #会话、覆盖范围和活动跟视图一起收成恢复状态
    return {
        'sessionId':_必须文本(值.get('sessionId')),
        'inherited':_非负整数(值.get('inherited')),
        'awaitingSeed':等待切断,
        'hasTurn':有轮次,
        'toolCount':_非负整数(值.get('toolCount')),
        'covered':_非负整数(值.get('covered')),
        'lastReportEnd':_数(值.get('lastReportEnd')),
        'activity':校验活动(值.get('activity')),
        'preparedImport':预备,
        'calls':调用表,
        'view':校验视图(值.get('view')),
    }


def _校验调用(值):
    '一次工具调用和它写下的树'
    if not isinstance(值,dict):
        raise 记录无效('调用必须是对象')
    结果={'id':_必须文本(值.get('id')),'tree':校验树标识(值.get('tree'))}
    if 'receipt' in 值:
        if 值['receipt'] is None:
            结果['receipt']=None
        else:
            结果['receipt']=校验回执(值['receipt'])
    if 'continuation' in 值 and 值['continuation'] is not None:
        结果['continuation']=校验导入续作(值['continuation'])
    if 'notified' in 值 and 值['notified'] is not None:
        if 值['notified'] is not True:
            raise 记录无效('notified 只能是 true')
        结果['notified']=True
    return 结果
