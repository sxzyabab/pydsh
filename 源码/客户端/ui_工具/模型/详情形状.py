'''详情卡的只读形状与共用读法。

形状一次定在这里，三个详情派生器直接构造，绘制端直接读字段，
中间不再经过字符串键字典。
'''
import json
from dataclasses import dataclass as 数据类
from .工具块 import 解析JSON,是记录

__all__=[
    '详情字段','详情徽章','详情状态','详情位置','代码段','详情项','详情分组','详情卡',
    '非空文本','计算徽章','计算字段标签',
    '标量文本','检视条目','空态详情',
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


@数据类(frozen=True)
class 详情字段:
    '一组名与值文本。都已转成文本'
    标签:str
    值文本:str


@数据类(frozen=True)
class 详情徽章:
    '一枚徽章。色调决定配色，缺席时按中性'
    标签:str
    色调:str='neutral'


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


def 非空文本(值):
    '去空白后仍有可见文本'
    return type(值) is str and 值.strip()!=''


def 计算徽章(状态):
    '已记录状态的中文名与静态语义色。未知状态保留原文'
    if 状态=='running':
        标签='运行中'
    elif 状态=='idle':
        标签='空闲'
    elif 状态=='ready':
        标签='就绪'
    elif 状态=='inactive':
        标签='未运行'
    elif 状态=='provisioning':
        标签='准备中'
    elif 状态=='failed' or 状态=='error':
        标签='失败'
    elif 状态 in ('completed','complete','done'):
        标签='已完成'
    elif 状态=='pending':
        标签='待处理'
    elif 状态=='in_progress':
        标签='进行中'
    elif 状态=='deleted':
        标签='已删除'
    elif 状态=='killed':
        标签='已取消'
    elif 状态=='blocked':
        标签='受阻'
    elif 状态=='accepted':
        标签='已接收'
    elif 状态=='queued':
        标签='已入队'
    else:
        标签=状态
    # 名字定下来之后，再按成功、错误、警告、信息四组上色
    语气='neutral'
    if 状态 in 成功态:
        语气='success'
    elif 状态 in 错误态:
        语气='error'
    elif 状态 in 警告态:
        语气='warning'
    elif 状态 in 信息态:
        语气='info'
    return 详情徽章(标签=标签,色调=语气)


def 计算字段标签(键名):
    '已知字段走中文，扩展字段保留原名'
    # 协议字段名对上产品标签，对不上就留原名
    if 键名=='id':
        return 'ID'
    if 键名=='revision':
        return '版本'
    if 键名=='platform':
        return '平台'
    if 键名=='provider':
        return '提供方'
    if 键名=='model':
        return '模型'
    if 键名=='role':
        return '角色'
    if 键名=='context':
        return '上下文'
    if 键名=='ownerName':
        return '负责人'
    if 键名=='ready':
        return '可开始'
    if 键名=='blockedBy':
        return '前置任务'
    if 键名=='writeScopes':
        return '文件范围'
    if 键名=='writeScopeWarnings':
        return '提示'
    if 键名=='diagnostics':
        return '诊断'
    if 键名=='methods':
        return '方法'
    if 键名=='inputSchema':
        return '输入 Schema'
    if 键名=='outputSchema':
        return '输出 Schema'
    if 键名=='currentPackageId':
        return '当前包'
    if 键名=='nextPackageId':
        return '待运行的包'
    if 键名=='latestRun':
        return '最近运行'
    if 键名=='packages':
        return '版本包'
    if 键名=='registrations':
        return '注册项'
    if 键名=='props':
        return '属性'
    if 键名=='data':
        return '数据'
    if 键名=='source':
        return '来源'
    if 键名=='arguments':
        return '输入'
    if 键名=='content':
        return '内容'
    if 键名=='message':
        return '消息'
    if 键名=='messageId':
        return '消息 ID'
    if 键名=='status':
        return '状态'
    if 键名=='root':
        return '根节点'
    if 键名=='pid':
        return '进程 ID'
    if 键名=='type':
        return '类型'
    if 键名=='time':
        return '时间'
    if 键名=='seq':
        return '事件序号'
    if 键名=='turn':
        return '轮次'
    if 键名=='step':
        return '步骤'
    if 键名=='callId':
        return '调用 ID'
    if 键名=='agentsStarted':
        return '启动智能体数'
    if 键名=='output':
        return '输出'
    if 键名=='result':
        return '结果'
    return 键名


def 标量文本(值):
    '空、布尔或原文。其余编码成 JSON'
    if 值 is None:
        return '无'
    if type(值) is bool:
        return '是' if 值 else '否'
    if type(值) is str:
        return 值
    return json.dumps(值,ensure_ascii=False)


def _首个文本键(值,键列):
    '按顺序找第一个非空字符串键，返回 (键, 文本)'
    for 键 in 键列:
        if 非空文本(值.get(键)):
            return 键,值[键]
    return None,None


def _检视分组(键,字段值,深度):
    '一张 Schema 或一段参数摊成可折叠组'
    if 键=='arguments' and type(字段值) is str:
        参数=解析JSON(字段值)
        if 是记录(参数):
            return 详情分组(标签=计算字段标签(键),条目列=检视条目(参数,深度+1))
    return 详情分组(标签=计算字段标签(键),条目列=检视条目(字段值,深度+1))


def 检视条目(值,深度=0):
    '把开放检视记录摊成可读的条目列。太深收成 JSON，非记录降成一行'
    # 超过递归上限就不再往下拆
    if 深度>递归深度上限 and (type(值) is dict or type(值) is list):
        return (详情项(代码=代码段(
            文本=json.dumps(值,ensure_ascii=False,indent=2),语言=JSON语言)),)
    if type(值) is list:
        条目=[]
        for 项 in 值[:检视条目上限]:
            条目.extend(检视条目(项,深度+1))
        if len(值)>检视条目上限:
            条目.append(详情项(
                描述='另有 '+str(len(值)-检视条目上限)+' 项，可在「查看」中读取'))
        if len(条目)==0:
            return (详情项(描述='暂无结果'),)
        return tuple(条目)
    if not 是记录(值):
        return (详情项(描述=标量文本(值)),)
    标题键,标题=_首个文本键(值,检视标题键)
    说明键,说明=_首个文本键(值,检视说明键)
    字段列=[]
    分组列=[]
    for 键,字段值 in 值.items():
        if 键==标题键 or 键==说明键:
            continue
        if 键=='status' and type(字段值) is str:
            continue
        if 键=='inputSchema' or 键=='outputSchema':
            分组列.append(详情分组(
                标签=计算字段标签(键),
                条目列=(详情项(代码=代码段(
                    文本=json.dumps(字段值,ensure_ascii=False,indent=2),
                    语言=JSON语言)),),
            ))
            continue
        if type(字段值) is list and len(字段值)==0:
            continue
        if type(字段值) is dict or type(字段值) is list:
            分组列.append(_检视分组(键,字段值,深度))
        else:
            字段列.append(详情字段(标签=计算字段标签(键),值文本=标量文本(字段值)))
    徽章=None
    有状态=type(值.get('status')) is str
    if 有状态:
        徽章=计算徽章(值['status'])
    标题文=标题
    if 标题文 is None and (有状态 or 字段列 or 分组列):
        标题文='结果'
    return (详情项(
        标题=标题文,
        描述=说明,
        字段列=tuple(字段列),
        分组列=tuple(分组列),
        徽章=徽章,
    ),)


def 空态详情(条目列,摘要):
    '给一批结果一致的空态说明与卡顶说明'
    return 详情卡(
        条目列=tuple(条目列),
        摘要=摘要,
        说明='调用结果',
        空态='暂无结果',
    )
