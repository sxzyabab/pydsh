'''详情卡的只读形状与共用读法。

形状一次定在这里，三个详情派生器直接构造，绘制端直接读字段，
中间不再经过字符串键字典。开放检视记录是外部 JSON，读进来就摊成条目。
'''
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from .工具块 import 工具块读取

__all__=[
    '详情字段','详情徽章','详情状态','详情位置','代码段','详情项','详情分组','详情卡',
    '详情文本工具',
]

成功态=frozenset(['completed','complete','done','accepted'])
错误态=frozenset(['failed','error'])
警告态=frozenset(['blocked','killed','pending','queued','inactive'])
信息态=frozenset(['running','in_progress','provisioning'])
检视标题键=('subject','title','name','pluginId','packageId','id','summary')
检视说明键=('description','purpose')
检视条目上限=40
递归深度上限=4
JSON语言='json'
无值文本='无'
真值文本='是'
假值文本='否'
状态结果标题='结果'
另有条目格式='另有 {} 项，可在「查看」中读取'
空结果文本='暂无结果'
调用结果说明='调用结果'
空态文本='暂无结果'

#协议字段名对上产品标签，对不上就留原名
字段标签表=frozendict({
    'id':'ID','revision':'版本','platform':'平台','provider':'提供方','model':'模型',
    'role':'角色','context':'上下文','ownerName':'负责人','ready':'可开始',
    'blockedBy':'前置任务','writeScopes':'文件范围','writeScopeWarnings':'提示',
    'diagnostics':'诊断','methods':'方法','inputSchema':'输入 Schema',
    'outputSchema':'输出 Schema','currentPackageId':'当前包','nextPackageId':'待运行的包',
    'latestRun':'最近运行','packages':'版本包','registrations':'注册项','props':'属性',
    'data':'数据','source':'来源','arguments':'输入','content':'内容','message':'消息',
    'messageId':'消息 ID','status':'状态','root':'根节点','pid':'进程 ID','type':'类型',
    'time':'时间','seq':'事件序号','turn':'轮次','step':'步骤','callId':'调用 ID',
    'agentsStarted':'启动智能体数','output':'输出',    'result':'结果',
})

#已记录状态到中文名。未知状态保留原文
状态标签表=frozendict({
    'running':'运行中','idle':'空闲','ready':'就绪','inactive':'未运行',
    'provisioning':'准备中','failed':'失败','error':'失败','completed':'已完成',
    'complete':'已完成','done':'已完成','pending':'待处理','in_progress':'进行中',
    'deleted':'已删除','killed':'已取消','blocked':'受阻','accepted':'已接收',
    'queued':'已入队',
})


@数据类(frozen=True)
class 详情字段:
    '一组名与值文本。都已转成文本'
    标签:str
    值文本:str

    @staticmethod
    def 计算标签(键名:str)->str:
        '已知字段走中文，扩展字段保留原名'
        return 字段标签表.get(键名,键名)


@数据类(frozen=True)
class 详情徽章:
    '一枚徽章。色调决定配色，缺席时按中性'
    标签:str
    色调:str='neutral'

    @classmethod
    def 从状态(类,状态:str)->详情徽章:
        '已记录状态的中文名与静态语义色。未知状态保留原文'
        标签=状态标签表.get(状态,状态)
        语气='neutral'
        if 状态 in 成功态:
            语气='success'
        elif 状态 in 错误态:
            语气='error'
        elif 状态 in 警告态:
            语气='warning'
        elif 状态 in 信息态:
            语气='info'
        return 类(标签=标签,色调=语气)


@数据类(frozen=True)
class 详情状态:
    '详情项头部的状态。状态值决定增减号与配色，标签是念给人听的'
    状态值:str
    标签:str


@数据类(frozen=True)
class 详情位置:
    '记录里的路径与行号。行号缺席表示打开整份文件'
    路径:str
    行号:int|None=None


@数据类(frozen=True)
class 代码段:
    '代码正文与语言。语言缺席时不出语言类名'
    文本:str
    语言:str|None=None


@数据类(frozen=True)
class 详情项:
    '''一条记录、回执或分组项的只读形状。

    标题缺席时没有标题行；
    行文列缺席表示没有行表，空元组仍画空列表；
    只增删改的项靠 变更值 决定增减号与行配色。'''
    标题:str|None=None
    副标题:str|None=None
    描述:str|None=None
    字段列:tuple=()
    行文列:tuple|None=None
    正文:str|None=None
    代码:代码段|None=None
    分组列:tuple=()
    状态:详情状态|None=None
    徽章:详情徽章|None=None
    变更值:str|None=None
    变更标签:str|None=None
    上一状态:str|None=None
    位置:详情位置|None=None

    @classmethod
    def 从开放值(类,值:object,深度:int=0)->tuple:
        '''把开放检视记录摊成可读的条目列。太深收成 JSON，非记录降成一行。

        这是外部 JSON 的读取点，键名就是协议原文，所以按字典读。'''
        #超过递归上限就不再往下拆
        if 深度>递归深度上限 and (type(值) is dict or type(值) is list):
            return (类(代码=代码段(
                文本=json.dumps(值,ensure_ascii=False,indent=2),语言=JSON语言)),)
        if type(值) is list:
            条目=[]
            for 项 in 值[:检视条目上限]:
                条目.extend(类.从开放值(项,深度+1))
            if len(值)>检视条目上限:
                条目.append(类(描述=另有条目格式.format(len(值)-检视条目上限)))
            if len(条目)==0:
                return (类(描述=空结果文本),)
            return tuple(条目)
        if not 工具块读取.是记录(值):
            return (类(描述=详情文本工具.标量文本(值)),)
        标题键,标题=类.首个文本键(值,检视标题键)
        说明键,说明=类.首个文本键(值,检视说明键)
        字段列=[]
        分组列=[]
        for 键,字段值 in 值.items():
            if 键==标题键 or 键==说明键:
                continue
            if 键=='status' and type(字段值) is str:
                continue
            if 键=='inputSchema' or 键=='outputSchema':
                分组列.append(详情分组(
                    标签=详情字段.计算标签(键),
                    条目列=(类(代码=代码段(
                        文本=json.dumps(字段值,ensure_ascii=False,indent=2),
                        语言=JSON语言)),),
                ))
                continue
            if type(字段值) is list and len(字段值)==0:
                continue
            if type(字段值) is dict or type(字段值) is list:
                分组列.append(类.检视分组(键,字段值,深度))
            else:
                字段列.append(详情字段(
                    标签=详情字段.计算标签(键),值文本=详情文本工具.标量文本(字段值)))
        徽章=None
        有状态=type(值.get('status')) is str
        if 有状态:
            徽章=详情徽章.从状态(值['status'])
        标题文=标题
        if 标题文 is None and (有状态 or 字段列 or 分组列):
            标题文=状态结果标题
        return (类(
            标题=标题文,
            描述=说明,
            字段列=tuple(字段列),
            分组列=tuple(分组列),
            徽章=徽章,
        ),)

    @staticmethod
    def 首个文本键(值:dict,键列:tuple)->tuple:
        '按顺序找第一个非空字符串键，返回 (键, 文本)'
        for 键 in 键列:
            if 详情文本工具.非空文本(值.get(键)):
                return 键,值[键]
        return None,None

    @classmethod
    def 检视分组(类,键:str,字段值:object,深度:int)->详情分组:
        '一张 Schema 或一段参数摊成可折叠组'
        if 键=='arguments' and type(字段值) is str:
            参数=工具块读取.解析JSON(字段值)
            if 工具块读取.是记录(参数):
                return 详情分组(
                    标签=详情字段.计算标签(键),条目列=类.从开放值(参数,深度+1))
        return 详情分组(
            标签=详情字段.计算标签(键),条目列=类.从开放值(字段值,深度+1))


@数据类(frozen=True)
class 详情分组:
    '一组可折叠的条目。标签缺席时为空串'
    标签:str
    条目列:tuple


@数据类(frozen=True)
class 详情卡:
    '''一轮详情卡的全部材料。

    说明是卡顶部的一句，摘要是收起时的摘要，
    展开摘要是展开后用哪一句替换行摘要，空态是条目列为空时的那一句。'''
    条目列:tuple
    说明:str|None=None
    摘要:str|None=None
    展开摘要:str|None=None
    未变:详情分组|None=None
    空态:str|None=None

    @classmethod
    def 从空态(类,条目列:tuple|list,摘要:str)->详情卡:
        '给一批结果一致的空态说明与卡顶说明'
        return 类(
            条目列=tuple(条目列),
            摘要=摘要,
            说明=调用结果说明,
            空态=空态文本,
        )


class 详情文本工具:
    '详情卡里共用的一行文本读法'

    @staticmethod
    def 非空文本(值:object)->bool:
        '去空白后仍有可见文本'
        return type(值) is str and 值.strip()!=''

    @staticmethod
    def 标量文本(值:object)->str:
        '空、布尔或原文。其余编码成 JSON'
        if 值 is None:
            return 无值文本
        if type(值) is bool:
            return 真值文本 if 值 else 假值文本
        if type(值) is str:
            return 值
        return json.dumps(值,ensure_ascii=False)
