'会话日志里的时间线记录。字典只在投影与日志边界进出，进程内用任务对象'
from __future__ import annotations
lazy from ....工具.值 import (
    解析数据类,字段,数值,未出现,
    字段要求工具,
)
lazy from ..异常 import 记录无效
lazy from .记录 import 记录工具,状态表,优先级表

__all__=[
    '状态表','优先级表','进度分段','检查点字节','记录工具',
    '任务修订','时间线任务','任务校验工具',
]

进度分段=('done','active','pending','blocked')
检查点字节=2*1024*1024
笔记旧式=r'note-[0-9a-f]{16}'
时间上限=8640000000000000
标识上限=80
标题上限=120
说明上限=320
笔记上限=400
详情上限=4000

是状态值=字段要求工具.是枚举(状态表)
是模式值=字段要求工具.是枚举(('serial','parallel'))


class 优先级工具:
    '用户选的优先级判定'
    @staticmethod
    def 是优先级(值:object)->object:
        '用户选的优先级，或明确的空'
        if 值 is None:
            return None
        if 值 not in 优先级表:
            raise ValueError('优先级不在 P0 到 P3')
        return 值


################################ 记录 ################################

@解析数据类(错误=记录无效)
class 任务修订:
    '任务历史里的一次编辑，字段已校验且不可变'
    父级:str|None=字段(键名='parent',校验=字段要求工具.是标识)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限,首尾无空白=True)
    说明:str=字段(键名='description',最大长度=说明上限)
    状态:str=字段(键名='status',校验=是状态值)
    完成:tuple[数值,...]=字段(键名='done',校验=字段要求工具.是完成度)
    笔记:str=字段(键名='note',最大长度=笔记上限)
    详情:str=字段(键名='details',最大长度=详情上限)
    优先级:str|None=字段(键名='priority',校验=优先级工具.是优先级)
    时刻:数值=字段(键名='at',校验=字段要求工具.是时间戳)
    进度:数值=字段(键名='progress',最小值=0,最大值=1)
    先前进度:数值|None=字段(键名='previousProgress',最小值=0,最大值=1)
    权重:数值=字段(键名='weight',正数=True)

    def 到字典(自身)->dict:
        '写回任务历史的线路字段。完成度是数组'
        数据=自身.转字典()
        数据['done']=list(数据['done'])
        return 数据


@解析数据类(错误=记录无效)
class 时间线任务:
    '一棵树里的一条任务。进程内只认这一份，写回日志时再转字典'
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    父级:str|None=字段(键名='parent',校验=字段要求工具.是标识)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限,首尾无空白=True)
    说明:str=字段(键名='description',最大长度=说明上限)
    状态:str=字段(键名='status',校验=是状态值)
    完成:tuple[数值,...]=字段(键名='done',校验=字段要求工具.是完成度)
    时间份额:数值=字段(键名='timeShare',正数=True)
    剩余:数值|None=字段(键名='remaining',最小值=0)
    模式:str=字段(键名='mode',校验=是模式值)
    笔记:str=字段(键名='note',最大长度=笔记上限)
    详情:str=字段(键名='details',最大长度=详情上限)
    优先级:str|None=字段(键名='priority',校验=优先级工具.是优先级)
    历史:tuple[任务修订,...]=字段(键名='history')
    创建时刻:数值=字段(键名='createdAt',校验=字段要求工具.是时间戳)
    更新时刻:数值=字段(键名='updatedAt',校验=字段要求工具.是时间戳)

    def 转字典(自身)->dict:
        '写回会话记录里的完整任务对象。完成度是数组'
        数据=自身.转字典()
        数据['done']=list(数据['done'])
        return 数据


@解析数据类(错误=记录无效)
class 任务补丁:
    '一次任务更新。id 必填，其余字段可缺'
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    父级:str|None|未出现=字段(键名='parent',校验=字段要求工具.是标识)
    标题:str|未出现=字段(键名='title',最小长度=1,最大长度=标题上限,首尾无空白=True)
    说明:str|未出现=字段(键名='description',最大长度=说明上限)
    状态:str|未出现=字段(键名='status',校验=是状态值)
    完成:tuple[数值,...]|未出现=字段(键名='done',校验=字段要求工具.是完成度)
    时间份额:数值|未出现=字段(键名='timeShare',正数=True)
    剩余:数值|None|未出现=字段(键名='remaining',最小值=0)
    模式:str|未出现=字段(键名='mode',校验=是模式值)
    笔记:str|未出现=字段(键名='note',最大长度=笔记上限)
    详情:str|未出现=字段(键名='details',最大长度=详情上限)
    子树:bool|未出现=字段(键名='subtree')


@解析数据类(错误=记录无效)
class 任务树:
    '一棵任务树和它的任务表'
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限,首尾无空白=True)
    说明:str=字段(键名='description',最大长度=说明上限)
    任务表:tuple[时间线任务,...]=字段(键名='tasks')
    创建时刻:数值=字段(键名='createdAt',校验=字段要求工具.是时间戳)
    末次任务更新:数值|未出现=字段(键名='lastTaskUpdate',校验=字段要求工具.是时间戳)


@解析数据类(错误=记录无效)
class 回执行:
    '回执里的一行任务变化'
    标识:str=字段(键名='id',校验=字段要求工具.是标识)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限)
    笔记:str=字段(键名='note',最大长度=笔记上限)
    状态:str=字段(键名='status',校验=是状态值)
    之前:数值=字段(键名='before',最小值=0,最大值=1)
    之后:数值=字段(键名='after',最小值=0,最大值=1)


@解析数据类(错误=记录无效)
class 任务回执:
    '一次任务更新后给对话卡片的变化。普通工具文本不含它'
    版本:int=字段(键名='version',最小值=1,最大值=1)
    树:str=字段(键名='tree',校验=字段要求工具.是标识)
    标题:str=字段(键名='title',最小长度=1,最大长度=标题上限)
    分支:str|None=字段(键名='branch',最大长度=标题上限)
    时刻:数值=字段(键名='at',校验=字段要求工具.是时间戳)
    上次时刻:数值|None=字段(键名='previousAt',校验=字段要求工具.是时间戳)
    之前:数值=字段(键名='before',最小值=0,最大值=1)
    之后:数值=字段(键名='after',最小值=0,最大值=1)
    总数:int=字段(键名='total',最小值=1,最大值=1000)
    任务表:tuple[回执行,...]=字段(键名='tasks',最小长度=1,最大长度=6)


################################ 工具 ################################

class 任务校验工具:
    '任务、树与回执线路记录的入口校验'
    @staticmethod
    def 校验任务标识(值:object)->str:
        '树内由模型指定的标识，去空白后 1 到 80 字'
        return 字段要求工具.是标识(值)

    @staticmethod
    def 校验树标识(值:object)->str:
        '宿主分配的树标识'
        return 字段要求工具.是标识(值)

    @staticmethod
    def 校验报告标识(值:object)->str:
        '报告标识'
        return 字段要求工具.是标识(值)

    @staticmethod
    def 校验笔记标识(值:object)->str:
        '新笔记是 uuid，旧日志里还有 note- 加 16 位十六进制'
        return 字段要求工具.是笔记标识(值)

    @staticmethod
    def 校验优先级(值:object)->str|None:
        '用户选的优先级，或明确的空'
        return 优先级工具.是优先级(值)

    @staticmethod
    def 校验时间戳(值:object)->object:
        '墙钟毫秒'
        return 字段要求工具.是时间戳(值)

    @staticmethod
    def 校验任务(值:object)->dict:
        '一棵树里的一条任务，含编辑历史'
        return 时间线任务.解析(值).转字典()

    @staticmethod
    def 校验修订(值:object)->任务修订:
        '历史里的一次编辑。进度是 0 到 1'
        return 任务修订.解析(值)

    @staticmethod
    def 校验补丁(值:object)->dict:
        '一次任务更新。只写出现的字段'
        记录=任务补丁.解析(值)
        结果={'id':记录.标识}
        对应={
            'parent':记录.父级,'title':记录.标题,'description':记录.说明,
            'status':记录.状态,'done':记录.完成,'timeShare':记录.时间份额,
            'remaining':记录.剩余,'mode':记录.模式,'note':记录.笔记,
            'details':记录.详情,'subtree':记录.子树,
        }
        for 键,值 in 对应.items():
            if 值 is not 缺席:
                结果[键]=list(值) if 键=='done' else 值
        return 结果

    @staticmethod
    def 校验树(值:object)->dict:
        '一棵任务树和它的任务表'
        return 任务树.解析(值).转字典()

    @staticmethod
    def 校验回执(值:object)->dict:
        '一次任务更新后给对话卡片的变化'
        return 任务回执.解析(值).转字典()

    @staticmethod
    def 校验任务状态(值:object)->dict:
        '任务当前字段。历史由校验任务另收'
        记录=时间线任务.解析({'history':[],**值} if 'history' not in 值 else 值)
        结果=记录.转字典()
        结果.pop('history',None)
        return 结果

    @staticmethod
    def 校验父标识(值:object)->str|None:
        '根任务的父级是空'
        if 值 is None:
            return None
        return 字段要求工具.是标识(值)

    @staticmethod
    def 校验状态值(值:object)->str:
        '任务状态闭集'
        return 是状态值(值)

    @staticmethod
    def 校验模式值(值:object)->str:
        '组内是串行还是并行'
        return 是模式值(值)

    @staticmethod
    def 校验完成(值:object)->tuple:
        '完成单位和总单位。总单位必须大于 0'
        return 字段要求工具.是完成度(值)

    @staticmethod
    def 包装任务表(任务表:list)->list:
        '投影里的任务字典收成进程内对象'
        return [时间线任务.解析(项) for 项 in 任务表]

    @staticmethod
    def 任务表转字典(任务表:list)->list:
        '进程内任务对象写回投影字典'
        return [项.转字典() for 项 in 任务表]

    @staticmethod
    def 包装树(树:dict)->dict:
        '一棵树的任务表收成对象，树本身仍是字典'
        下一=dict(树)
        下一['tasks']=任务校验工具.包装任务表(树['tasks'])
        return 下一

    @staticmethod
    def 包装树表(树表:list)->list:
        '投影里的树表，任务收成对象'
        return [任务校验工具.包装树(树) for 树 in 树表]


################################ 旧调用名 ################################
#进程内对象统一用 解析 入口；从原始 是同一入口的旧名

时间线任务.从原始=staticmethod(时间线任务.解析)
任务修订.从字典=staticmethod(任务修订.解析)
