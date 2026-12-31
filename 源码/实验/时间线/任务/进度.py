'任务图的一次原子修改、历史和加权进度。输入列表不会被改写'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ..记录.记录 import 进度分段 as 分段名表

__all__=[
    '分段份额','进度分段','进度度量','进度项','进度表','任务进度工具',
]


@数据类(frozen=True)
class 分段份额:
    '某一展示状态在进度条里的份额、叶子数和标题'
    份额: float
    叶子数: int
    标题: tuple


@数据类(frozen=True)
class 进度分段:
    '完成、进行中、待开始和阻塞四段的份额'
    完成: 分段份额
    进行中: 分段份额
    待开始: 分段份额
    阻塞: 分段份额

    @staticmethod
    def 空()->进度分段:
        '四种展示状态的空份额'
        空份=分段份额(0,0,())
        return 进度分段(空份,空份,空份,空份)

    def 按名(自身,段名:str)->分段份额:
        '按线路段名取一段。段名不在四种里就抛错'
        if 段名=='done':
            return 自身.完成
        if 段名=='active':
            return 自身.进行中
        if 段名=='pending':
            return 自身.待开始
        if 段名=='blocked':
            return 自身.阻塞
        raise ValueError('未知进度分段：'+str(段名))

    def 到字典(自身)->dict:
        '写回分段进度的线路对象'
        return {
            'done':{'fraction':自身.完成.份额,'leaves':自身.完成.叶子数,'titles':list(自身.完成.标题)},
            'active':{'fraction':自身.进行中.份额,'leaves':自身.进行中.叶子数,'titles':list(自身.进行中.标题)},
            'pending':{'fraction':自身.待开始.份额,'leaves':自身.待开始.叶子数,'titles':list(自身.待开始.标题)},
            'blocked':{'fraction':自身.阻塞.份额,'leaves':自身.阻塞.叶子数,'titles':list(自身.阻塞.标题)},
        }


@数据类(frozen=True)
class 进度度量:
    '一个任务或虚拟根的加权完成度、剩余时间和展示状态'
    进度: object
    剩余: object
    状态: str
    分段: object=None

    def 到摘要字典(自身)->dict:
        '写回给模型与界面的进度摘要'
        return {'progress':自身.进度,'status':自身.状态}


@数据类(frozen=True)
class 进度项:
    '进度表里一个任务标识对应的度量'
    任务标识: object
    度量: 进度度量


@数据类(frozen=True)
class 进度表:
    '按任务标识索引的进度度量，虚拟根用空标识'
    各项: tuple

    def 获取(自身,标识:object)->进度度量|None:
        '按任务标识查度量。没有就是空'
        for 项 in 自身.各项:
            if 项.任务标识==标识:
                return 项.度量
        return None


class 任务进度工具:
    '任务图与续作的加权进度度量'
    @staticmethod
    def 度量全部(任务表:list,带分段:bool=False)->进度表:
        '每片叶子和每个组只量一次。空标识是虚拟根'
        子表={}
        for 任务 in 任务表:
            if 任务.状态=='retired':
                continue
            父=任务.父级
            if 父 not in 子表:
                子表[父]=[]
            子表[父].append(任务)
        结果={}

        def 访问(标识:object,模式:str)->进度度量|None:
            '自底向上合成这一支的进度'
            行表=子表.get(标识)
            if 行表 is None:
                return None
            值表=[]
            for 任务 in 行表:
                值=访问(任务.标识,任务.模式)
                if 值 is None:
                    进度=1 if 任务.状态=='done' else 任务.完成[0]/任务.完成[1]
                    剩余=0 if 任务.状态=='done' else 任务.剩余
                    分段=None
                    if 带分段:
                        分段=任务进度工具.叶子分段(进度,任务.状态,任务.标题)
                    值=进度度量(进度,剩余,任务.状态,分段)
                结果[任务.标识]=值
                值表.append((任务,值))
            最大=max(任务.时间份额 for 任务 in 行表)
            合计=0
            for 任务,值 in 值表:
                合计+=任务.时间份额/最大
            状态表=[值.状态 for 任务,值 in 值表]
            if all(状态=='done' for 状态 in 状态表):
                状态='done'
            elif 'active' in 状态表:
                状态='active'
            elif 'blocked' in 状态表:
                状态='blocked'
            elif 'paused' in 状态表:
                状态='paused'
            else:
                状态='pending'
            时长=[]
            有未知=False
            for 任务,值 in 值表:
                if 值.剩余 is None:
                    有未知=True
                    时长.append(0)
                else:
                    时长.append(值.剩余)
            if 状态=='done':
                进度=1
            else:
                加权=0
                for 任务,值 in 值表:
                    份额=任务.时间份额/最大
                    加权+=份额*值.进度
                进度=min(0.9999,加权/合计)
            if 有未知:
                剩余=None
            elif 模式=='parallel':
                剩余=max(时长)
            else:
                剩余=sum(时长)
            基础=进度度量(进度,剩余,状态,None)
            if 带分段:
                分段=任务进度工具.合成分段(值表,最大,合计,基础,状态)
                值=进度度量(进度,剩余,状态,分段)
            else:
                值=基础
            结果[标识]=值
            return 值

        访问(None,'serial')
        return 进度表(tuple(进度项(标识,度量) for 标识,度量 in 结果.items()))

    @staticmethod
    def 叶子分段(进度:float,状态:str,标题:str)->进度分段:
        '一片叶子在展示分段里的空份额与自身份额'
        份额表={
            'done':[进度,0,[]],
            'active':[0,0,[]],
            'pending':[0,0,[]],
            'blocked':[0,0,[]],
        }
        其余=任务进度工具.其余状态(状态)
        份额表['done'][0]=进度
        份额表[其余][0]=1-进度
        段落=状态 if 状态=='done' else 其余
        份额表[段落][1]=1
        份额表[段落][2]=[标题]
        return 任务进度工具.从份额表(份额表)

    @staticmethod
    def 其余状态(状态:str)->str:
        '进行中和阻塞留在自己的段，其余未完成算待开始'
        if 状态=='active' or 状态=='blocked':
            return 状态
        return 'pending'

    @staticmethod
    def 从份额表(份额表:dict)->进度分段:
        '把四段的临时计算表收成不可变分段'
        return 进度分段(
            完成=分段份额(份额表['done'][0],份额表['done'][1],tuple(份额表['done'][2])),
            进行中=分段份额(份额表['active'][0],份额表['active'][1],tuple(份额表['active'][2])),
            待开始=分段份额(份额表['pending'][0],份额表['pending'][1],tuple(份额表['pending'][2])),
            阻塞=分段份额(份额表['blocked'][0],份额表['blocked'][1],tuple(份额表['blocked'][2])),
        )

    @staticmethod
    def 合成分段(值表:list,最大:object,合计:object,值:进度度量,状态:str)->进度分段:
        '组的分段按子级权重摊开，完成段跟总进度对齐'
        份额表={
            'done':[0.0,0,[]],
            'active':[0.0,0,[]],
            'pending':[0.0,0,[]],
            'blocked':[0.0,0,[]],
        }
        for 任务,子度量 in 值表:
            子分段=子度量.分段
            权重=(任务.时间份额/最大)/合计
            for 段名 in 分段名表:
                段=子分段.按名(段名)
                项=份额表[段名]
                项[0]+=权重*段.份额
                项[1]+=段.叶子数
                还能=6-len(项[2])
                if 还能>0:
                    项[2].extend(段.标题[:还能])
        份额表['done'][0]=值.进度
        其余=份额表['active'][0]+份额表['pending'][0]+份额表['blocked'][0]
        for 段名 in ('active','pending','blocked'):
            if 其余==0:
                份额表[段名][0]=0
            else:
                份额表[段名][0]=(份额表[段名][0]/其余)*(1-值.进度)
        if 其余==0:
            份额表[任务进度工具.其余状态(状态)][0]=1-值.进度
        return 任务进度工具.从份额表(份额表)
