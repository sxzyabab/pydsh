'视图物化、组存储发布与位置数据发布'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...异常 import 对话错误
lazy from ..组存储 import 会话组存储
lazy from .组装上下文 import 上下文工具
if 仅类型检查:
    from .组装上下文 import 会话上下文

__all__=['视图物化']

位置范围=('step','turn')


class 视图记录:
    '''一份已登记目标的物化记录。
    构建器与快照是运行态，替换视图时整份换掉，所以不冻结。'''

    def __init__(自身,定义:dict,组定义:object):
        '按视图定义建一份空记录'
        自身.目标=定义['target']
        自身.定义=定义
        自身.组定义=组定义
        自身.活动判断=None if 定义.get('isActive') is None else 定义['isActive']
        自身.构建器=None
        自身.快照=None

    def 是活动的(自身)->bool:
        '拥有者自己的活动判断。没有判断就算不活动'
        if 自身.活动判断 is None:
            return False
        return 自身.活动判断(自身.快照)

    def 取构建器(自身)->dict:
        '还没有构建器就按定义新建一份'
        if 自身.构建器 is None:
            自身.构建器=自身.定义['create']()
        return 自身.构建器


class 视图物化:
    '把上下文节点物化成已登记目标的视图快照'
    def flush(自身)->bool:
        '物化脏上下文并推进每个活动视图。有变化才返回真'
        #没有待替换、脏上下文或时间线脏就不动
        if (not 自身.待替换) and len(自身.脏)==0 and (not 自身.时间线脏):
            return False
        #整表替换位置数据，再替换每个活动视图
        if 自身.待替换:
            自身.替换位置数据()
            已更新=[]
            变更回合=自身.位置.取走变更回合()
            for 目标 in 自身.活动目标:
                视图=自身.视图.get(目标)
                if 视图 is None:
                    continue
                自身.更新视图(视图,True,自身.构建目标节点(目标,自身.按目标.get(目标)),变更回合)
                已更新.append(视图)
            自身.待替换=False
            自身.脏.clear()
            自身.按目标脏.clear()
            自身.时间线脏=False
            return 自身.发布视图(已更新)
        #只把脏位置数据和脏上下文增量套上去
        已更新=[]
        if 自身.应用脏位置数据():
            自身.时间线脏=True
        变更回合=自身.位置.取走变更回合()
        时间线脏=自身.时间线脏
        for 目标 in 自身.活动目标:
            视图=自身.视图.get(目标)
            if 视图 is None or 视图.构建器 is None:
                continue
            更新项=自身.构建目标更新(目标,自身.按目标脏.get(目标))
            if len(更新项)==0 and not 时间线脏:
                continue
            自身.更新视图(视图,False,更新项,变更回合)
            已更新.append(视图)
        自身.脏.clear()
        自身.按目标脏.clear()
        自身.时间线脏=False
        return 自身.发布视图(已更新)

    def activateTarget(自身,目标:str)->bool:
        '把目标放进单调活动集，并物化当前快照'
        视图=自身.视图.get(目标)
        if 目标 in 自身.活动目标:
            return False
        已发布=自身.flush()
        自身.活动目标.add(目标)
        if 视图 is None:
            return 已发布
        自身.替换视图(视图)
        自身.发布视图([视图])
        return True

    def snapshot(自身,目标:str)->object|None:
        '已登记目标的最新快照。还没激活则没有'
        视图=自身.视图.get(目标)
        if 视图 is None:
            return None
        return 视图.快照

    def get(自身,目标:str)->object|None:
        '视图快照存储的读取口'
        return 自身.snapshot(目标)

    def grouped(自身,目标:str)->object|None:
        '这个目标的分组视图'
        组=自身.组.get(目标)
        if 组 is None:
            return None
        return 组.存储

    def activityTargets(自身)->set:
        '拥有者认为当前快照有可见活动的目标'
        活动=set()
        for 目标 in 自身.活动目标:
            视图=自身.视图.get(目标)
            if 视图 is None:
                continue
            if 视图.是活动的():
                活动.add(视图.目标)
        return 活动

    def 构建节点(自身,上下文:会话上下文,目标:str)->dict|None:
        '定义画出这个目标的节点。键和目标必须稳定'
        定义=上下文.定义
        if 定义.get('target')!=目标 or 定义.get('buildViewNode') is None:
            return None
        节点=定义['buildViewNode'](上下文工具.快照(上下文))
        if 节点 is None:
            return None
        if 节点['key']!=上下文.键:
            raise 对话错误('conversation Definition "'+上下文.种类+'" returned unstable key "'+str(节点['key'])+'"; expected "'+上下文.键+'"')
        if 节点['target']!=目标:
            raise 对话错误('conversation Definition "'+上下文.种类+'" returned target "'+str(节点['target'])+'" while building "'+目标+'"')
        return 节点

    def 替换视图(自身,视图:视图记录):
        '用当前全部节点替换这个视图'
        自身.更新视图(视图,True,自身.构建目标节点(视图.目标,自身.按目标.get(视图.目标)),[])

    def 更新视图(自身,视图:视图记录,替换:bool,节点列:list,变更回合:list):
        '替换或增量套用构建器，分组输入不完整就失败'
        构建器=视图.取构建器()
        定义=视图.组定义
        if 定义 is not None and 构建器.get('groupInput') is None:
            raise 对话错误('conversation group target "'+视图.目标+'" requires builder.groupInput()')
        时间线=自身.位置.快照()
        if 替换:
            快照=构建器['replace']({'nodes':节点列,'timeline':时间线,'changedTurns':变更回合})
        else:
            快照=构建器['apply']({'upserts':节点列,'timeline':时间线,'changedTurns':变更回合})
        if 定义 is not None and 构建器.get('groupInput') is not None:
            组上下文=自身.组.get(视图.目标)
            初始=组上下文 is None
            if 组上下文 is None:
                组上下文={'definition':定义,'state':定义['create'](),'store':会话组存储()}
            输入=构建器['groupInput']()
            组上下文['state']=定义['update'](组上下文,输入)
            变更=定义['buildGroups'](组上下文)
            if (初始 or 输入['kind']=='replace') and (变更 is None or 变更.get('entries') is None or 变更['groups']['kind']!='replace'):
                raise 对话错误('conversation group target "'+视图.目标+'" requires complete grouping for replacement input')
            if 变更 is not None:
                组上下文['store'].准备并安装(变更,输入['readNode'])
            自身.组[视图.目标]=组上下文
        视图.快照=快照

    def 发布视图(自身,已更新:list)->bool:
        '构建器已经物化，视图快照可读就算发布了'
        return len(已更新)>0

    def 构建目标节点(自身,目标:str,上下文集:set|None)->list:
        '这个目标上全部非空节点'
        节点列=[]
        for 上下文 in 上下文集 or []:
            节点=自身.构建节点(上下文,目标)
            上下文.记当前(目标,节点)
            if 节点 is not None:
                节点列.append(节点)
        return 节点列

    def 构建目标更新(自身,目标:str,上下文集:set|None)->list:
        '脏上下文的节点。已经物化的节点不能撤回'
        更新=[]
        for 上下文 in 上下文集 or []:
            先前=上下文.读当前(目标)
            节点=自身.构建节点(上下文,目标)
            if 节点 is None and 先前 is not None:
                raise 对话错误('conversation Definition "'+上下文.种类+'" withdrew materialized target "'+目标+'"; return the same key with hidden visibility instead')
            上下文.记当前(目标,节点)
            if 节点 is not None:
                更新.append(节点)
        return 更新

    def 构建位置数据(自身,上下文:会话上下文,范围:str,先前:object)->dict|None:
        '定义发布的位置数据必须用自己的种类和声明的范围'
        定义=上下文.定义
        if 定义.get('buildLocationData') is None:
            return None
        数据=定义['buildLocationData'](上下文工具.快照(上下文),范围,先前)
        if 数据 is None:
            return None
        if 数据['kind']!=范围:
            raise 对话错误('conversation Definition "'+上下文.种类+'" published '+str(数据['kind'])+' data through its '+范围+' scope')
        if 数据['key']!=上下文.种类:
            raise 对话错误('conversation Definition "'+上下文.种类+'" published Location data key "'+str(数据['key'])+'"; expected its owned kind')
        回合=数据['turn']
        if not isinstance(回合,int) or isinstance(回合,bool) or 回合<0:
            raise 对话错误('conversation Definition "'+上下文.种类+'" published invalid turn '+str(回合))
        if 数据['kind']=='step':
            步=数据['step']
            if not isinstance(步,int) or isinstance(步,bool) or 步<0:
                raise 对话错误('conversation Definition "'+上下文.种类+'" published invalid step '+str(步))
        return 数据

    def 替换位置数据(自身):
        '每个范围整表替换。回合可以读到同一次刷新里的步骤数据'
        for 范围 in 位置范围:
            条目=[]
            for 上下文 in 自身.上下文.values():
                数据=自身.构建位置数据(上下文,范围,上下文.读位置数据(范围))
                上下文.记位置数据(范围,数据)
                if 数据 is not None:
                    条目.append({'owner':上下文.键,'data':数据})
            自身.位置.替换数据(条目)

    def 应用脏位置数据(自身)->bool:
        '只把脏上下文的位置数据差额写进去'
        变了=False
        for 范围 in 位置范围:
            变更=[]
            for 上下文 in 自身.脏:
                先前=上下文.读位置数据(范围)
                下一=自身.构建位置数据(上下文,范围,先前)
                if 先前 is 下一:
                    continue
                上下文.记位置数据(范围,下一)
                变更.append({'owner':上下文.键,'previous':先前,'next':下一})
            if 自身.位置.应用数据(变更):
                变了=True
        return 变了

