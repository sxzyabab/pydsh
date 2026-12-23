'会话日志里的时间线记录。字典只在投影与日志边界进出，进程内用任务对象'
from __future__ import annotations
import uuid
from dataclasses import dataclass as 数据类
from ..异常 import 记录无效
from .记录 import (
    状态表,优先级表,笔记旧式,时间上限,记录工具,
)

__all__=[
    '任务修订','时间线任务','任务校验工具',
]


@数据类(frozen=True)
class 任务修订:
    '任务历史里的一次编辑，字段已校验且不可变'
    父级: object
    标题: str
    说明: str
    状态: str
    完成: tuple
    笔记: str
    详情: str
    优先级: object
    时刻: object
    进度: object
    先前进度: object
    权重: object

    @staticmethod
    def 从字典(值:object)->任务修订:
        '校验一条历史修订并收成值对象'
        数据=记录工具.校验对象(值,[
            'parent','title','description','status','done','note','details',
            'priority','at','progress','previousProgress','weight',
        ])
        return 任务修订(
            父级=任务校验工具.校验父标识(数据['parent']),
            标题=记录工具.校验去空白(数据['title'],1,120),
            说明=记录工具.校验文本(数据['description'],320),
            状态=任务校验工具.校验状态值(数据['status']),
            完成=任务校验工具.校验完成(数据['done']),
            笔记=记录工具.校验文本(数据['note'],400),
            详情=记录工具.校验文本(数据['details'],4000),
            优先级=任务校验工具.校验优先级(数据['priority']),
            时刻=任务校验工具.校验时间戳(数据['at']),
            进度=记录工具.校验比例(数据['progress']),
            先前进度=记录工具.校验可空比例(数据['previousProgress']),
            权重=记录工具.校验正数(数据['weight']),
        )

    def 到字典(自身)->dict:
        '写回任务历史的线路字段'
        return {
            'parent':自身.父级,
            'title':自身.标题,
            'description':自身.说明,
            'status':自身.状态,
            'done':list(自身.完成),
            'note':自身.笔记,
            'details':自身.详情,
            'priority':自身.优先级,
            'at':自身.时刻,
            'progress':自身.进度,
            'previousProgress':自身.先前进度,
            'weight':自身.权重,
        }


@数据类(frozen=True)
class 时间线任务:
    '一棵树里的一条任务。进程内只认这一份，写回日志时再转字典'
    标识: str
    父级: object
    标题: str
    说明: str
    状态: str
    完成: tuple
    时间份额: object
    剩余: object
    模式: str
    笔记: str
    详情: str
    优先级: object
    历史: tuple
    创建时刻: object
    更新时刻: object

    @staticmethod
    def 从原始(值:dict)->时间线任务:
        '把已经校验过的任务字典收成对象'
        历史=[]
        for 项 in 值['history']:
            历史.append(任务修订.从字典(项))
        return 时间线任务(
            值['id'],
            值['parent'],
            值['title'],
            值['description'],
            值['status'],
            (值['done'][0],值['done'][1]),
            值['timeShare'],
            值['remaining'],
            值['mode'],
            值['note'],
            值['details'],
            值['priority'],
            tuple(历史),
            值['createdAt'],
            值['updatedAt'],
        )

    def 转字典(自身)->dict:
        '写回会话记录里的完整任务对象'
        return {
            'id':自身.标识,
            'parent':自身.父级,
            'title':自身.标题,
            'description':自身.说明,
            'status':自身.状态,
            'done':[自身.完成[0],自身.完成[1]],
            'timeShare':自身.时间份额,
            'remaining':自身.剩余,
            'mode':自身.模式,
            'note':自身.笔记,
            'details':自身.详情,
            'priority':自身.优先级,
            'history':[修订.到字典() for 修订 in 自身.历史],
            'createdAt':自身.创建时刻,
            'updatedAt':自身.更新时刻,
        }


class 任务校验工具:
    '任务、树与回执线路记录的入口校验'
    @staticmethod
    def 校验任务标识(值:object)->str:
        '树内由模型指定的标识，去空白后 1 到 80 字'
        return 记录工具.校验标识(值)

    @staticmethod
    def 校验树标识(值:object)->str:
        '宿主分配的树标识'
        return 记录工具.校验标识(值)

    @staticmethod
    def 校验报告标识(值:object)->str:
        '报告标识'
        return 记录工具.校验标识(值)

    @staticmethod
    def 校验笔记标识(值:object)->str:
        '新笔记是 uuid，旧日志里还有 note- 加 16 位十六进制'
        if isinstance(值,str) and 笔记旧式.fullmatch(值) is not None:
            return 值
        if not isinstance(值,str):
            raise 记录无效('笔记标识必须是字符串')
        try:
            uuid.UUID(值)
        except ValueError:
            raise 记录无效('笔记标识必须是 uuid')
        return 值

    @staticmethod
    def 校验优先级(值:object)->str|None:
        '用户选的优先级，或明确的空'
        if 值 is None:
            return None
        if 值 not in 优先级表:
            raise 记录无效('优先级不在 P0 到 P3')
        return 值

    @staticmethod
    def 校验时间戳(值:object)->int|float:
        '墙钟毫秒。拒绝布尔和非有限数'
        if not 记录工具.是数(值) or 值<0 or 值>时间上限:
            raise 记录无效('时间戳超出范围')
        return 值

    @staticmethod
    def 校验任务(值:object)->dict:
        '一棵树里的一条任务，含编辑历史'
        状态=任务校验工具.校验任务状态(值)
        历史=[]
        if 'history' in 值:
            if not isinstance(值['history'],list):
                raise 记录无效('任务历史必须是列表')
            for 项 in 值['history']:
                历史.append(任务校验工具.校验修订(项).到字典())
        状态['history']=历史
        return 状态

    @staticmethod
    def 校验修订(值:object)->任务修订:
        '历史里的一次编辑。进度是 0 到 1'
        return 任务修订.从字典(值)

    @staticmethod
    def 校验补丁(值:object)->dict:
        '一次任务更新。id 必填，其余字段可缺'
        if not isinstance(值,dict):
            raise 记录无效('任务补丁必须是对象')
        允许={
            'id','parent','title','description','status','done','timeShare',
            'remaining','mode','note','details','subtree',
        }
        for 键 in 值:
            if 键 not in 允许:
                raise 记录无效('任务补丁有未知字段')
        if 'id' not in 值:
            raise 记录无效('任务补丁缺少 id')
        结果={'id':任务校验工具.校验任务标识(值['id'])}
        if 'parent' in 值:
            结果['parent']=任务校验工具.校验父标识(值['parent'])
        if 'title' in 值:
            结果['title']=记录工具.校验去空白(值['title'],1,120)
        if 'description' in 值:
            结果['description']=记录工具.校验文本(值['description'],320)
        if 'status' in 值:
            结果['status']=任务校验工具.校验状态值(值['status'])
        if 'done' in 值:
            结果['done']=list(任务校验工具.校验完成(值['done']))
        if 'timeShare' in 值:
            结果['timeShare']=记录工具.校验正数(值['timeShare'])
        if 'remaining' in 值:
            结果['remaining']=记录工具.校验非负或空(值['remaining'])
        if 'mode' in 值:
            结果['mode']=任务校验工具.校验模式值(值['mode'])
        if 'note' in 值:
            结果['note']=记录工具.校验文本(值['note'],400)
        if 'details' in 值:
            结果['details']=记录工具.校验文本(值['details'],4000)
        if 'subtree' in 值:
            if 值['subtree'] is not True and 值['subtree'] is not False:
                raise 记录无效('subtree 必须是布尔')
            结果['subtree']=值['subtree']
        return 结果

    @staticmethod
    def 校验树(值:object)->dict:
        '一棵任务树和它的任务表'
        数据=记录工具.校验对象(值,['id','title','description','tasks','createdAt'],可选=(
            'lastTaskUpdate',))
        任务表=[]
        if not isinstance(数据['tasks'],list):
            raise 记录无效('任务表必须是列表')
        for 项 in 数据['tasks']:
            任务表.append(任务校验工具.校验任务(项))
        结果={
            'id':任务校验工具.校验树标识(数据['id']),
            'title':记录工具.校验去空白(数据['title'],1,120),
            'description':记录工具.校验文本(数据['description'],320),
            'tasks':任务表,
            'createdAt':记录工具.校验数(数据['createdAt']),
        }
        if 'lastTaskUpdate' in 数据:
            结果['lastTaskUpdate']=任务校验工具.校验时间戳(数据['lastTaskUpdate'])
        return 结果

    @staticmethod
    def 校验回执(值:object)->dict:
        '一次任务更新后给对话卡片的变化。普通工具文本不含它'
        数据=记录工具.校验对象(值,[
            'version','tree','title','branch','at','previousAt','before',
            'after','total','tasks',
        ])
        if 数据['version']!=1:
            raise 记录无效('回执版本必须是 1')
        任务表=[]
        if not isinstance(数据['tasks'],list):
            raise 记录无效('回执任务必须是列表')
        if len(数据['tasks'])<1 or len(数据['tasks'])>6:
            raise 记录无效('回执任务数量超出 1 到 6')
        for 项 in 数据['tasks']:
            行=记录工具.校验对象(项,['id','title','note','status','before','after'])
            任务表.append({
                'id':任务校验工具.校验任务标识(行['id']),
                'title':记录工具.校验文本长度(行['title'],1,120),
                'note':记录工具.校验文本(行['note'],400),
                'status':任务校验工具.校验状态值(行['status']),
                'before':记录工具.校验比例(行['before']),
                'after':记录工具.校验比例(行['after']),
            })
        总数=记录工具.校验正整数(数据['total'],1000)
        if 总数<len(任务表):
            raise 记录无效('回执总数不能小于列出的任务')
        上次=数据['previousAt']
        if 上次 is not None:
            上次=任务校验工具.校验时间戳(上次)
        return {
            'version':1,
            'tree':任务校验工具.校验树标识(数据['tree']),
            'title':记录工具.校验文本长度(数据['title'],1,120),
            'branch':记录工具.校验可空文本(数据['branch'],120),
            'at':任务校验工具.校验时间戳(数据['at']),
            'previousAt':上次,
            'before':记录工具.校验比例(数据['before']),
            'after':记录工具.校验比例(数据['after']),
            'total':总数,
            'tasks':任务表,
        }

    @staticmethod
    def 校验任务状态(值:object)->dict:
        '任务当前字段。历史由校验任务另收'
        数据=记录工具.校验对象(值,[
            'id','parent','title','description','status','done','timeShare',
            'remaining','mode','note','details','createdAt','updatedAt',
        ],可选=('priority','history'))
        优先级=None
        if 'priority' in 数据:
            优先级=任务校验工具.校验优先级(数据['priority'])
        return {
            'id':任务校验工具.校验任务标识(数据['id']),
            'parent':任务校验工具.校验父标识(数据['parent']),
            'title':记录工具.校验去空白(数据['title'],1,120),
            'description':记录工具.校验文本(数据['description'],320),
            'status':任务校验工具.校验状态值(数据['status']),
            'done':list(任务校验工具.校验完成(数据['done'])),
            'timeShare':记录工具.校验正数(数据['timeShare']),
            'remaining':记录工具.校验非负或空(数据['remaining']),
            'mode':任务校验工具.校验模式值(数据['mode']),
            'note':记录工具.校验文本(数据['note'],400),
            'details':记录工具.校验文本(数据['details'],4000),
            'priority':优先级,
            'createdAt':记录工具.校验数(数据['createdAt']),
            'updatedAt':记录工具.校验数(数据['updatedAt']),
        }

    @staticmethod
    def 校验父标识(值:object)->str|None:
        '根任务的父级是空'
        if 值 is None:
            return None
        return 任务校验工具.校验任务标识(值)

    @staticmethod
    def 校验状态值(值:object)->str:
        '任务状态闭集'
        if 值 not in 状态表:
            raise 记录无效('任务状态不合法')
        return 值

    @staticmethod
    def 校验模式值(值:object)->str:
        '组内是串行还是并行'
        if 值!='serial' and 值!='parallel':
            raise 记录无效('任务模式不合法')
        return 值

    @staticmethod
    def 校验完成(值:object)->tuple:
        '完成单位和总单位。总单位必须大于 0'
        if not isinstance(值,(list,tuple)) or len(值)!=2:
            raise 记录无效('完成度必须是两个数')
        已完成=记录工具.校验非负数(值[0])
        总数=记录工具.校验正数(值[1])
        return (已完成,总数)

    @staticmethod
    def 包装任务表(任务表:list)->list:
        '投影里的任务字典收成进程内对象'
        结果=[]
        for 项 in 任务表:
            结果.append(时间线任务.从原始(项))
        return 结果

    @staticmethod
    def 任务表转字典(任务表:list)->list:
        '进程内任务对象写回投影字典'
        结果=[]
        for 项 in 任务表:
            结果.append(项.转字典())
        return 结果

    @staticmethod
    def 包装树(树:dict)->dict:
        '一棵树的任务表收成对象，树本身仍是字典'
        下一=dict(树)
        下一['tasks']=任务校验工具.包装任务表(树['tasks'])
        return 下一

    @staticmethod
    def 包装树表(树表:list)->list:
        '投影里的树表，任务收成对象'
        结果=[]
        for 树 in 树表:
            结果.append(任务校验工具.包装树(树))
        return 结果

