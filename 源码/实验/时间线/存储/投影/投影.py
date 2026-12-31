'从会话日志折出时间线。坏记录留着原状态，分叉切断之前的报告不带过来'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from .....内核.会话 import 插件记录工具
lazy from ...记录.校验视图 import 视图校验工具
lazy from ...策略.周期 import 周期工具
lazy from .折叠 import 批注折叠工具
lazy from .树 import 树折叠工具
lazy from .状态 import 状态工具
lazy from .....会话.会话投影 import 投影定义
if 仅类型检查:
    from .....依赖.cordis import 上下文
    from .....内核.会话 import 会话,会话事件

__all__=['时间线投影']


class 时间线投影:
    '时间线投影的登记、折叠入口与事件驱动'
    @staticmethod
    def 登记(上下文:上下文)->可调用:
        '先登记投影，再给工具和调度器一个同步的读取口'
        上下文.sessionProjections.登记(时间线投影.创建定义())

        def 读取(会话:会话)->object:
            '当前水位上的恢复状态'
            return 上下文.sessionProjections.状态(会话,'timeline')

        return 读取

    @staticmethod
    def 创建定义()->投影定义:
        '重放时间线记录，并在分叉点继承计划'
        return 投影定义(
            'timeline',9,视图校验工具.校验状态,时间线投影.初值,时间线投影.应用,
            状态工具.获取视图,视图校验工具.校验视图,
        )

    @staticmethod
    def 折叠记录(状态:dict,记录:dict)->dict:
        '把一条已经校验过形状的变更叠到当前状态。对不上就返回原来的状态'
        类型=记录['type']
        if 类型=='plugin:timeline/import' or 类型=='plugin:timeline/import-ready':
            return 批注折叠工具.折叠导入(状态,记录)
        if 类型=='plugin:timeline/remove':
            return 批注折叠工具.折叠移除(状态,记录)
        if 类型=='plugin:timeline/annotation':
            return 批注折叠工具.折叠批注(状态,记录)
        if 类型=='plugin:timeline/delivery':
            return 批注折叠工具.折叠送达(状态,记录)
        if 类型=='plugin:timeline/reply':
            return 批注折叠工具.折叠回复(状态,记录)
        if 类型=='plugin:timeline/priority':
            return 树折叠工具.折叠优先级(状态,记录)
        if 类型=='plugin:timeline/tree':
            return 树折叠工具.折叠树(状态,记录)
        if 类型=='plugin:timeline/select':
            return 树折叠工具.折叠选择(状态,记录)
        if 类型=='plugin:timeline/report':
            return 树折叠工具.折叠报告(状态,记录)
        if 类型=='plugin:timeline/failure':
            return 树折叠工具.折叠失败(状态,记录)
        return 状态

    @staticmethod
    def 初值(头:dict)->dict:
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

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '分叉切断结束上一支还挂着的请求。切断之前只继承计划，不继承报告'
        if 事件.类型=='session/end-seed':
            数据=事件.数据 if isinstance(事件.数据,dict) else {}
            if 数据.get('inherited') is True:
                return 状态工具.切断(状态,事件)
        if 状态.get('awaitingSeed') is True:
            改写=时间线投影.继承改写(状态,事件)
            if 改写 is None:
                return 状态
            return 改写
        if 事件.序号<状态['inherited']:
            改写=时间线投影.继承改写(状态,事件)
            if 改写 is None:
                return 状态
            return 改写
        活动=状态['activity']
        if 事件.类型=='turn/start':
            下一=dict(状态)
            下一['hasTurn']=True
            下一活动=dict(活动)
            下一活动['open']=事件.时间戳
            下一['activity']=下一活动
            return 下一
        if 事件.类型=='turn/end' and 活动['open'] is not None:
            收起=dict(活动)
            收起['open']=None
            收起['ranges']=周期工具.合并区间(list(活动['ranges'])+[[活动['open'],事件.时间戳]])
            下一=dict(状态)
            下一['activity']=状态工具.保留活动(收起,事件.时间戳,状态['lastReportEnd'])
            return 下一
        if 事件.类型=='tool/call':
            下一=dict(状态)
            下一['toolCount']=状态['toolCount']+1
            return 下一
        if 事件.类型=='agent/inbox/spliced':
            return 状态工具.标记续作已通知(状态,事件)
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is None:
            return 状态
        return 时间线投影.折叠记录(状态,记录)

    @staticmethod
    def 继承改写(状态:dict,事件:会话事件)->dict|None:
        '继承前缀里的记录改写会话标识再折，报告与失败不继承'
        记录=插件记录工具.解析插件记录(事件)
        if 记录 is None or not str(记录['type']).startswith('plugin:timeline/'):
            return None
        if 记录['type']=='plugin:timeline/report' or 记录['type']=='plugin:timeline/failure':
            return None
        if not isinstance(记录['data'],dict):
            return None
        改写=dict(记录['data'])
        改写['sessionId']=状态['sessionId']
        return 时间线投影.折叠记录(状态,{'type':记录['type'],'data':改写})
