'会话日志里的时间线报告记录。字典只在投影与日志边界进出，进程内用报告对象'
from __future__ import annotations
lazy from ....工具.值 import (
    解析数据类,字段,未出现,缺席,数值,字段要求工具,
)
lazy from ..异常 import 记录无效

__all__=['时间线摘要','时间线报告','报告校验工具']

报告来源表=('model','no-activity')


class 区间工具:
    '报告活动区间的判定'
    @staticmethod
    def 是区间(值:object)->object:
        '起点早于终点'
        if not isinstance(值,(list,tuple)) or len(值)!=2:
            raise ValueError('区间必须是两个数')
        起点=值[0]
        终点=值[1]
        for 端点 in (起点,终点):
            if isinstance(端点,bool) or not isinstance(端点,(int,float)):
                raise ValueError('区间端点必须是数')
        if 终点<=起点:
            raise ValueError('区间终点必须晚于起点')
        return (起点,终点)

    @staticmethod
    def 是区间表(值:object)->object:
        '区间数组'
        if not isinstance(值,list):
            raise ValueError('区间必须是数组')
        return tuple(区间工具.是区间(项) for 项 in 值)


@解析数据类(错误=记录无效)
class 摘要:
    '一份报告的三段摘要。回放旧报告时待定与用户动作各留五条'
    进展:tuple[str,...]=字段(键名='progress',校验=字段要求工具.是句子表,元素最小长度=1,元素最大长度=4)
    待定:tuple[str,...]=字段(键名='uncertainties',校验=字段要求工具.是句子表,元素最大长度=5)
    用户动作:tuple[str,...]=字段(键名='userActions',校验=字段要求工具.是句子表,元素最大长度=5)


@解析数据类(错误=记录无效)
class 活动:
    '只留在宿主上的轮次时间，给报告生成用'
    起点:数值=字段(键名='start')
    较早工作毫秒:数值=字段(键名='olderWorkMs',最小值=0)
    区间:tuple[tuple[数值,数值],...]=字段(键名='ranges',校验=区间工具.是区间表)
    开放:数值|None=字段(键名='open')


@解析数据类(错误=记录无效)
class 报告:
    '一份区间报告或汇总报告'
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    层级:int=字段(键名='level',最小值=0,最大值=4)
    起点:数值=字段(键名='start',校验=字段要求工具.是时间戳)
    终点:数值=字段(键名='end',校验=字段要求工具.是时间戳)
    策略:str=字段(键名='policy',最小长度=1)
    子项:tuple[str,...]=字段(键名='children',元素最小长度=1)
    来源:str=字段(键名='source',校验=字段要求工具.是枚举(报告来源表))
    工具数:int=字段(键名='toolCount',最小值=0)
    已覆盖:int=字段(键名='covered',最小值=0)
    上下文序号:int=字段(键名='contextSeq',最小值=0)
    摘要:摘要=字段(键名='summary')
    创建时刻:数值|未出现=字段(键名='createdAt',校验=字段要求工具.是时间戳)
    工作毫秒:数值|未出现=字段(键名='workMs',最小值=0)
    区间:tuple[tuple[数值,数值],...]|未出现=字段(键名='ranges',校验=区间工具.是区间表)

    def 转字典(自身)->dict:
        '写回会话记录里的报告对象'
        结果=自身.转字典()
        结果['children']=list(结果['children'])
        if 'ranges' in 结果:
            结果['ranges']=[list(一段) for 一段 in 结果['ranges']]
        return 结果


class 报告校验工具:
    '摘要、活动与报告线路记录的入口校验'
    @staticmethod
    def 校验摘要(值:object)->dict:
        '回放旧报告用：uncertainties 与 userActions 各留五条，比新报告的写作规则宽'
        记录=摘要.解析(值)
        结果=记录.转字典()
        结果['progress']=list(结果['progress'])
        结果['uncertainties']=list(结果['uncertainties'])
        结果['userActions']=list(结果['userActions'])
        return 结果

    @staticmethod
    def 校验活动(值:object)->dict:
        '只留在宿主上的轮次时间，给报告生成用'
        记录=活动.解析(值)
        结果=记录.转字典()
        结果['ranges']=[list(一段) for 一段 in 结果['ranges']]
        return 结果

    @staticmethod
    def 校验报告(值:object)->dict:
        '一份区间报告或汇总报告'
        记录=报告.解析(值)
        for 一段 in (记录.区间 if 记录.区间 is not 缺席 else ()):
            if 一段[0]<记录.起点 or 一段[1]>记录.终点:
                raise 记录无效('工作区间必须落在报告覆盖之内')
        return 记录.转字典()

    @staticmethod
    def 包装报告表(报告表:list)->list:
        '投影里的报告字典收成进程内对象'
        return [报告.解析(项) for 项 in 报告表]

    @staticmethod
    def 校验区间(值:object)->list:
        '起点早于终点'
        return list(区间工具.是区间(值))


时间线摘要=摘要
时间线报告=报告
