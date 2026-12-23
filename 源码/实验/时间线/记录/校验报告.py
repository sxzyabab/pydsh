'会话日志里的时间线记录。字典只在投影与日志边界进出，进程内用报告对象'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from ..异常 import 记录无效
from .记录 import 记录工具
from .校验任务 import 任务校验工具

__all__=['时间线摘要','时间线报告','报告校验工具']


class 报告校验工具:
    '摘要、活动与报告线路记录的入口校验'
    @staticmethod
    def 校验摘要(值:object)->dict:
        '回放旧报告用：uncertainties 与 userActions 各留五条，比新报告的写作规则宽'
        数据=记录工具.校验对象(值,['progress','uncertainties','userActions'])
        return {
            'progress':记录工具.校验句子表(数据['progress'],1,4),
            'uncertainties':记录工具.校验句子表(数据['uncertainties'],0,5),
            'userActions':记录工具.校验句子表(数据['userActions'],0,5),
        }

    @staticmethod
    def 校验活动(值:object)->dict:
        '只留在宿主上的轮次时间，给报告生成用'
        数据=记录工具.校验对象(值,['start','olderWorkMs','ranges','open'])
        区间表=[]
        if not isinstance(数据['ranges'],list):
            raise 记录无效('活动区间必须是列表')
        for 项 in 数据['ranges']:
            区间表.append(报告校验工具.校验区间(项))
        开放=数据['open']
        if 开放 is not None:
            开放=记录工具.校验数(开放)
        return {
            'start':记录工具.校验数(数据['start']),
            'olderWorkMs':记录工具.校验非负数(数据['olderWorkMs']),
            'ranges':区间表,
            'open':开放,
        }

    @staticmethod
    def 校验报告(值:object)->dict:
        '一份区间报告或汇总报告'
        数据=记录工具.校验对象(值,[
            'id','level','start','end','policy','children','source','toolCount',
            'covered','contextSeq','summary',
        ],可选=('createdAt','workMs','ranges'))
        起点=任务校验工具.校验时间戳(数据['start'])
        终点=任务校验工具.校验时间戳(数据['end'])
        子项=[]
        if not isinstance(数据['children'],list):
            raise 记录无效('子报告必须是列表')
        for 项 in 数据['children']:
            子项.append(任务校验工具.校验报告标识(项))
        来源=数据['source']
        if 来源!='model' and 来源!='no-activity':
            raise 记录无效('报告来源不合法')
        区间=None
        if 'ranges' in 数据 and 数据['ranges'] is not None:
            区间=[]
            if not isinstance(数据['ranges'],list):
                raise 记录无效('报告区间必须是列表')
            for 项 in 数据['ranges']:
                一段=报告校验工具.校验区间(项)
                if 一段[0]<起点 or 一段[1]>终点:
                    raise 记录无效('工作区间必须落在报告覆盖之内')
                区间.append(一段)
        层级=记录工具.校验整数范围(数据['level'],0,4)
        结果={
            'id':任务校验工具.校验报告标识(数据['id']),
            'level':层级,
            'start':起点,
            'end':终点,
            'policy':记录工具.校验必须文本(数据['policy']),
            'children':子项,
            'source':来源,
            'toolCount':记录工具.校验非负整数(数据['toolCount']),
            'covered':记录工具.校验非负整数(数据['covered']),
            'contextSeq':记录工具.校验非负整数(数据['contextSeq']),
            'summary':报告校验工具.校验摘要(数据['summary']),
        }
        if 'createdAt' in 数据 and 数据['createdAt'] is not None:
            结果['createdAt']=任务校验工具.校验时间戳(数据['createdAt'])
        if 'workMs' in 数据 and 数据['workMs'] is not None:
            结果['workMs']=记录工具.校验非负数(数据['workMs'])
        if 区间 is not None:
            结果['ranges']=区间
        return 结果

    @staticmethod
    def 包装报告表(报告表:list)->list:
        '投影里的报告字典收成进程内对象'
        结果=[]
        for 项 in 报告表:
            结果.append(时间线报告.从原始(项))
        return 结果

    @staticmethod
    def 校验区间(值:object)->list:
        '起点早于终点'
        if not isinstance(值,(list,tuple)) or len(值)!=2:
            raise 记录无效('区间必须是两个数')
        起点=记录工具.校验数(值[0])
        终点=记录工具.校验数(值[1])
        if 终点<=起点:
            raise 记录无效('区间终点必须晚于起点')
        return [起点,终点]


@数据类(frozen=True)
class 时间线摘要:
    '一份报告的三段摘要'
    进展: tuple
    待定: tuple
    用户动作: tuple

    @staticmethod
    def 从原始(值:dict)->时间线摘要:
        '校验过的摘要字典收成对象'
        return 时间线摘要(
            tuple(值['progress']),
            tuple(值['uncertainties']),
            tuple(值['userActions']),
        )

    def 转字典(自身)->dict:
        '写回线路摘要对象'
        return {
            'progress':list(自身.进展),
            'uncertainties':list(自身.待定),
            'userActions':list(自身.用户动作),
        }


@数据类(frozen=True)
class 时间线报告:
    '一份区间报告或汇总报告。进程内只认这一份'
    标识: str
    层级: int
    起点: object
    终点: object
    策略: str
    子项: tuple
    来源: str
    工具数: int
    已覆盖: int
    上下文序号: int
    摘要: 时间线摘要
    创建时刻: object
    工作毫秒: object
    区间: object

    @staticmethod
    def 从原始(值:dict)->时间线报告:
        '校验过的报告字典收成对象'
        区间=None
        if 'ranges' in 值 and 值['ranges'] is not None:
            区间=tuple((一段[0],一段[1]) for 一段 in 值['ranges'])
        return 时间线报告(
            值['id'],
            值['level'],
            值['start'],
            值['end'],
            值['policy'],
            tuple(值['children']),
            值['source'],
            值['toolCount'],
            值['covered'],
            值['contextSeq'],
            时间线摘要.从原始(值['summary']),
            值['createdAt'] if 'createdAt' in 值 else None,
            值['workMs'] if 'workMs' in 值 else None,
            区间,
        )

    def 转字典(自身)->dict:
        '写回会话记录里的报告对象'
        结果={
            'id':自身.标识,
            'level':自身.层级,
            'start':自身.起点,
            'end':自身.终点,
            'policy':自身.策略,
            'children':list(自身.子项),
            'source':自身.来源,
            'toolCount':自身.工具数,
            'covered':自身.已覆盖,
            'contextSeq':自身.上下文序号,
            'summary':自身.摘要.转字典(),
        }
        if 自身.创建时刻 is not None:
            结果['createdAt']=自身.创建时刻
        if 自身.工作毫秒 is not None:
            结果['workMs']=自身.工作毫秒
        if 自身.区间 is not None:
            结果['ranges']=[[一段[0],一段[1]] for 一段 in 自身.区间]
        return 结果
