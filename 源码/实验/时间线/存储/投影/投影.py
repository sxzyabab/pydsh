'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from .....内核.会话 import 解析插件记录
from ...记录.校验视图 import 校验状态,校验视图
from ...策略.周期 import 合并区间
from .折叠 import _折叠批注,_折叠导入,_折叠移除,_折叠送达,_折叠回复
from .树 import _折叠报告,_折叠选择,_折叠树,_折叠失败,_折叠优先级
from .状态 import _切断,_取出视图,_保留活动,_标记续作已通知

__all__=['创建投影','折叠记录','登记投影']


def 登记投影(上下文):
    '先登记投影，再给工具和调度器一个同步的读取口'
    上下文.sessionProjections.登记(创建投影())

    def 读取(会话):
        '当前水位上的恢复状态'
        return 上下文.sessionProjections.状态(会话,'timeline')

    return 读取


def 创建投影():
    '重放时间线记录，并在分叉点继承计划'
    return {
        'key':'timeline',
        'stateVersion':9,
        'stateSchema':校验状态,
        'wire':{
            'viewSchema':校验视图,
            'view':_取出视图,
            'summary':False,
        },
        'init':_初值,
        'apply':_应用,
    }


def 折叠记录(状态,记录):
    '把一条已经校验过形状的变更叠到当前状态。对不上就返回原来的状态'
    类型=记录['type']
    if 类型=='plugin:timeline/import' or 类型=='plugin:timeline/import-ready':
        return _折叠导入(状态,记录)
    if 类型=='plugin:timeline/remove':
        return _折叠移除(状态,记录)
    if 类型=='plugin:timeline/annotation':
        return _折叠批注(状态,记录)
    if 类型=='plugin:timeline/delivery':
        return _折叠送达(状态,记录)
    if 类型=='plugin:timeline/reply':
        return _折叠回复(状态,记录)
    if 类型=='plugin:timeline/priority':
        return _折叠优先级(状态,记录)
    if 类型=='plugin:timeline/tree':
        return _折叠树(状态,记录)
    if 类型=='plugin:timeline/select':
        return _折叠选择(状态,记录)
    if 类型=='plugin:timeline/report':
        return _折叠报告(状态,记录)
    if 类型=='plugin:timeline/failure':
        return _折叠失败(状态,记录)
    return 状态


def _初值(头):
    '新会话从空计划开始。已播种的会话先把前缀里的报告挡在切断之前'
    已播种=头.get('isSeeded') is True
    return {
        'sessionId':头['id'],
        'inherited':0,
        'awaitingSeed':已播种,
        'hasTurn':已播种,
        'toolCount':0,
        'covered':0,
        'lastReportEnd':头['createdAt'],
        'activity':{
            'start':头['createdAt'],
            'olderWorkMs':0,
            'ranges':[],
            'open':None,
        },
        'preparedImport':None,
        'calls':[],
        'view':{
            'trees':[],
            'annotations':[],
            'activeTreeId':None,
            'reports':[],
            'error':None,
        },
    }


def _应用(状态,事件):
    '分叉切断结束上一支还挂着的请求。切断之前只继承计划，不继承报告'
    #播种结束并且继承了前缀时，切断还没结果的控制请求
    if not isinstance(事件,dict) or 'type' not in 事件:
        return 状态
    if 事件['type']=='session/end-seed':
        数据=事件.get('data') if isinstance(事件.get('data'),dict) else {}
        if 数据.get('inherited') is True:
            return _切断(状态,事件)
    #还在等切断，或序号还在继承水位之前：报告不带过来，其余改写会话标识再折
    if 状态.get('awaitingSeed') is True:
        记录=解析插件记录(事件)
        if 记录 is None or not str(记录['type']).startswith('plugin:timeline/'):
            return 状态
        if 记录['type']=='plugin:timeline/report' or 记录['type']=='plugin:timeline/failure':
            return 状态
        if not isinstance(记录['data'],dict):
            return 状态
        改写=dict(记录['data'])
        改写['sessionId']=状态['sessionId']
        return 折叠记录(状态,{'type':记录['type'],'data':改写})
    if 'seq' in 事件 and isinstance(事件['seq'],int) and 事件['seq']<状态['inherited']:
        记录=解析插件记录(事件)
        if 记录 is None or not str(记录['type']).startswith('plugin:timeline/'):
            return 状态
        if 记录['type']=='plugin:timeline/report' or 记录['type']=='plugin:timeline/failure':
            return 状态
        if not isinstance(记录['data'],dict):
            return 状态
        改写=dict(记录['data'])
        改写['sessionId']=状态['sessionId']
        return 折叠记录(状态,{'type':记录['type'],'data':改写})
    #轮次起止记活动区间；工具调用只加计数
    活动=状态['activity']
    if 事件['type']=='turn/start':
        下一=dict(状态)
        下一['hasTurn']=True
        下一活动=dict(活动)
        下一活动['open']=事件['time']
        下一['activity']=下一活动
        return 下一
    if 事件['type']=='turn/end' and 活动['open'] is not None:
        收起=dict(活动)
        收起['open']=None
        收起['ranges']=合并区间(list(活动['ranges'])+[[活动['open'],事件['time']]])
        下一=dict(状态)
        下一['activity']=_保留活动(收起,事件['time'],状态['lastReportEnd'])
        return 下一
    if 事件['type']=='tool/call':
        下一=dict(状态)
        下一['toolCount']=状态['toolCount']+1
        return 下一
    #收件箱拼接用来标记续作已通知，其余插件记录再折叠
    if 事件['type']=='agent/inbox/spliced':
        return _标记续作已通知(状态,事件)
    记录=解析插件记录(事件)
    if 记录 is None:
        return 状态
    return 折叠记录(状态,记录)
