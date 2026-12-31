'会话日志里的时间线视图记录。字典只在投影与日志边界进出'
from __future__ import annotations
lazy from ....工具.值 import 解析数据类,字段,未出现,数值,字段要求工具,是标记
lazy from ..异常 import 记录无效
lazy from .校验任务 import 任务校验工具,任务树,任务回执
lazy from .校验批注 import 批注校验工具,批注
lazy from .校验报告 import 报告校验工具,报告,活动
lazy from .校验记录 import 记录校验工具,导入记录,导入续作

__all__=['视图校验工具']

是标记真=是标记(True)


@解析数据类(错误=记录无效)
class 调用:
    '一次工具调用和它写下的树'
    标识:str=字段(键名='id',最小长度=1)
    树:str=字段(键名='tree',校验=字段要求工具.是标识)
    回执:任务回执|None|未出现=字段(键名='receipt')
    续作:导入续作|未出现=字段(键名='continuation')
    已通知:bool|未出现=字段(键名='notified',校验=是标记真)


@解析数据类(错误=记录无效)
class 界面视图:
    '发给界面的时间线视图'
    树表:tuple[任务树,...]=字段(键名='trees')
    批注表:tuple[批注,...]=字段(键名='annotations',默认值=())
    活动树:str|None|未出现=字段(键名='activeTreeId',校验=字段要求工具.是标识)
    报告表:tuple[报告,...]=字段(键名='reports')
    错误:str|None|未出现=字段(键名='error')


@解析数据类(错误=记录无效)
class 恢复状态:
    '投影恢复状态。视图同时是发给界面的那一份'
    会话:str=字段(键名='sessionId',最小长度=1)
    继承条数:int=字段(键名='inherited',最小值=0)
    等待播种:bool=字段(键名='awaitingSeed',默认值=False)
    有轮次:bool=字段(键名='hasTurn',默认值=False)
    工具数:int=字段(键名='toolCount',最小值=0)
    已覆盖:int=字段(键名='covered',最小值=0)
    末次报告终点:数值=字段(键名='lastReportEnd')
    活动:活动=字段(键名='activity')
    预备导入:导入记录|None=字段(键名='preparedImport')
    调用表:tuple[调用,...]=字段(键名='calls',默认值=(),最大长度=64)
    视图:界面视图=字段(键名='view')


class 视图校验工具:
    '宿主恢复状态与发给界面的视图记录入口校验'
    @staticmethod
    def 校验视图(值:object)->dict:
        '发给界面的时间线视图'
        return 界面视图.解析(值).转字典()

    @staticmethod
    def 校验状态(值:object)->dict:
        '投影恢复状态。视图同时是发给界面的那一份'
        return 恢复状态.解析(值).转字典()

    @staticmethod
    def 校验调用(值:object)->dict:
        '一次工具调用和它写下的树'
        return 调用.解析(值).转字典()

    @staticmethod
    def 包装视图(视图:dict)->dict:
        '界面或宿主读到的视图，任务、讨论和报告改成对象'
        下一=dict(视图)
        下一['trees']=任务校验工具.包装树表(视图['trees'])
        下一['annotations']=批注校验工具.包装批注表(视图['annotations'])
        下一['reports']=报告校验工具.包装报告表(视图['reports'])
        return 下一

    @staticmethod
    def 包装状态(状态:dict)->dict:
        '宿主读到的投影状态，视图里的记录改成对象'
        下一=dict(状态)
        下一['view']=视图校验工具.包装视图(状态['view'])
        return 下一
