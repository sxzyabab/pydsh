'可带走的任务树。和会话存储、插件版本无关，写之前先把整张图校验完'
import json
from copy import deepcopy as 深拷贝
from ....基础设施.通用工具 import 毫秒转UTC的ISO文本带Z
from ..记录.记录 import 新建标识,检查点字节
from ..记录.校验任务 import (
    校验树标识,校验任务标识,校验时间戳,校验修订,状态表,优先级表)
from .任务 import 补任务
from .历史 import 记录任务历史
from ..异常 import 记录无效,时间线错误

__all__=['检查点']

解码=json.loads
编码=json.dumps


def _最后更新(树):
    '没有任务时用树的创建时间'
    时刻=树['createdAt']
    for 任务 in 树['tasks']:
        if 任务['updatedAt']>时刻:
            时刻=任务['updatedAt']
    return 时刻


def _校验文件(值):
    '检查点文件。任务和讨论都有上限'
    #必须是对象，键只能是格式里那几项，版本固定为 1
    if not isinstance(值,dict):
        raise 记录无效('检查点必须是对象')
    允许={
        'format','version','title','description','elapsedMs','tasks',
        'discussions','metadata',
    }
    for 键 in 值:
        if 键 not in 允许:
            raise 记录无效('检查点有未知字段')
    if 值.get('format')!='dsh-timeline-tree' or 值.get('version')!=1:
        raise 记录无效('检查点格式必须是 dsh-timeline-tree 版本 1')
    #标题必有；说明和经过时间缺了就留空
    if not isinstance(值.get('title'),str) or len(值['title'].strip())<1 or len(值['title'].strip())>120:
        raise 记录无效('标题长度不合法')
    说明=''
    if 'description' in 值 and 值['description'] is not None:
        if not isinstance(值['description'],str) or len(值['description'])>320:
            raise 记录无效('说明过长')
        说明=值['description']
    经过=None
    if 'elapsedMs' in 值 and 值['elapsedMs'] is not None:
        经过=值['elapsedMs']
        if isinstance(经过,bool) or not isinstance(经过,(int,float)) or 经过<0:
            raise 记录无效('经过时间不合法')
        if 经过>9007199254740991:
            raise 记录无效('经过时间超出安全整数')
    #任务最多 1000，讨论最多 10000，元数据只能是对象
    if not isinstance(值.get('tasks'),list) or len(值['tasks'])>1000:
        raise 记录无效('任务数量超出 1000')
    任务表=[]
    for 项 in 值['tasks']:
        任务表.append(_校验文件任务(项))
    讨论表=[]
    if 'discussions' in 值 and 值['discussions'] is not None:
        if not isinstance(值['discussions'],list) or len(值['discussions'])>10000:
            raise 记录无效('讨论数量超出 10000')
        for 项 in 值['discussions']:
            讨论表.append(_校验文件讨论(项))
    元数据=None
    if 'metadata' in 值 and 值['metadata'] is not None:
        if not isinstance(值['metadata'],dict):
            raise 记录无效('元数据必须是对象')
        元数据=值['metadata']
    #校验过的字段收成一份固定形状
    结果={
        'format':'dsh-timeline-tree',
        'version':1,
        'title':值['title'].strip(),
        'description':说明,
        'elapsedMs':经过,
        'tasks':任务表,
        'discussions':讨论表,
        'metadata':元数据,
    }
    return 结果


def _校验文件任务(值):
    '文件里的任务。状态和完成度都可以省略'
    #必须是对象；父级和状态可以省略，写了就要合法
    if not isinstance(值,dict):
        raise 记录无效('任务必须是对象')
    允许={
        'id','parent','title','description','status','done','weight',
        'note','details','priority','history',
    }
    for 键 in 值:
        if 键 not in 允许:
            raise 记录无效('任务有未知字段')
    父=None
    if 'parent' in 值:
        父=None if 值['parent'] is None else 校验任务标识(值['parent'])
    状态=值.get('status')
    if 状态 is not None and 状态 not in 状态表:
        raise 记录无效('任务状态不合法')
    #完成度、权重、优先级和历史各自检查，缺了留空
    完成=None
    if 'done' in 值 and 值['done'] is not None:
        完成=值['done']
        if not isinstance(完成,(list,tuple)) or len(完成)!=2:
            raise 记录无效('完成度必须是两个数')
    权重=值.get('weight')
    if 权重 is not None and (isinstance(权重,bool) or not isinstance(权重,(int,float)) or 权重<=0):
        raise 记录无效('权重必须为正数')
    优先级=值.get('priority')
    if 优先级 is not None and 优先级 not in 优先级表:
        raise 记录无效('优先级不合法')
    历史=[]
    if 'history' in 值 and 值['history'] is not None:
        if not isinstance(值['history'],list):
            raise 记录无效('历史必须是列表')
        for 项 in 值['history']:
            历史.append(校验修订(项))
    #标识交给校验函数，文本缺省用空串
    return {
        'id':校验任务标识(值.get('id')),
        'parent':父,
        'title':值.get('title'),
        'description':值.get('description') or '',
        'status':状态,
        'done':None if 完成 is None else list(完成),
        'weight':权重,
        'note':值.get('note') or '',
        'details':值.get('details') or '',
        'priority':优先级,
        'history':历史,
    }


def _校验文件讨论(值):
    '文件里的讨论。任务可以省略，表示整棵树'
    if not isinstance(值,dict):
        raise 记录无效('讨论必须是对象')
    for 键 in 值:
        if 键 not in ('task','text','createdAt','reply'):
            raise 记录无效('讨论有未知字段')
    if not isinstance(值.get('text'),str):
        raise 记录无效('讨论正文不合法')
    文本=值['text'].strip()
    if len(文本)<1 or len(文本)>4000:
        raise 记录无效('讨论正文长度不合法')
    任务=None
    if 'task' in 值 and 值['task'] is not None:
        任务=校验任务标识(值['task'])
    创建=None
    if 'createdAt' in 值 and 值['createdAt'] is not None:
        创建=校验时间戳(值['createdAt'])
    回复=None
    if 'reply' in 值 and 值['reply'] is not None:
        回复值=值['reply']
        if not isinstance(回复值,dict):
            raise 记录无效('回复必须是对象')
        回复文本=回复值.get('text')
        if not isinstance(回复文本,str) or len(回复文本.strip())<1:
            raise 记录无效('回复正文不合法')
        回复={'text':回复文本.strip()}
        if 'createdAt' in 回复值 and 回复值['createdAt'] is not None:
            回复['createdAt']=校验时间戳(回复值['createdAt'])
    return {'task':任务,'text':文本,'createdAt':创建,'reply':回复}


class 检查点:
    '一份版本 1 的计划。空文本、默认值和没有用的元数据在导出时丢掉'
    def __init__(自身,数据,任务表):
        '调用方走从文本或从树，不直接拼未校验的数据'
        自身.数据=数据
        自身.任务表=任务表

    def 从文本(文本):
        '按 UTF-8 字节限制读完，再校验整张任务图'
        if len(文本.encode('utf-8'))>检查点字节:
            raise 时间线错误('时间线检查点超过 2 MiB')
        try:
            值=解码(文本)
        except json.JSONDecodeError as 错误:
            raise 时间线错误('时间线检查点不是 JSON') from 错误
        return 检查点.从值(值)

    def 从值(值):
        '文件里的值和任务编辑走同一套图和进度检查'
        #文件先过检查点校验，再把优先级和历史从补丁里拆开
        try:
            数据=_校验文件(值)
        except 记录无效 as 错误:
            raise 时间线错误('时间线检查点不合法：'+str(错误)) from 错误
        元数据={}
        补丁表=[]
        for 任务 in 数据['tasks']:
            元数据[任务['id']]={
                'priority':任务['priority'],
                'history':任务['history'],
            }
            补丁={'id':任务['id'],'title':任务['title']}
            if 任务['parent'] is not None:
                补丁['parent']=任务['parent']
            if 任务['description']!='':
                补丁['description']=任务['description']
            if 任务['status'] is not None:
                补丁['status']=任务['status']
            if 任务['done'] is not None:
                补丁['done']=任务['done']
            if 任务['weight'] is not None:
                补丁['timeShare']=任务['weight']
            if 任务['note']!='':
                补丁['note']=任务['note']
            if 任务['details']!='':
                补丁['details']=任务['details']
            补丁表.append(补丁)
        #没有任务就空表；有任务就走和编辑同一套图检查
        if len(数据['tasks'])==0:
            任务表=[]
        else:
            try:
                任务表=补任务((),补丁表,0,1000,'checkpoint')
            except 记录无效 as 错误:
                raise 时间线错误('时间线检查点不合法：'+str(错误)) from 错误
            改后=[]
            for 任务 in 任务表:
                下一=dict(任务)
                附加=元数据[任务['id']]
                下一['priority']=附加['priority']
                下一['history']=附加['history']
                改后.append(下一)
            任务表=改后
        #讨论不能指向这棵树里没有的任务
        标识集={任务['id'] for 任务 in 任务表}
        for 讨论 in 数据['discussions']:
            if 讨论['task'] is not None and 讨论['task'] not in 标识集:
                raise 时间线错误('时间线检查点的讨论指向了未知任务')
        其余={键:数据[键] for 键 in 数据 if 键!='tasks'}
        return 检查点(其余,任务表)

    def 从树(树,批注表,现在,会话标识,插件版本=None):
        '导出已经确认的树和普通讨论。进行中的请求不带走'
        #叶子都完成或退出时，结束时刻用最后一次更新，否则用现在
        都完成=all(
            任务['status']=='done' or 任务['status']=='retired' for 任务 in 树['tasks']
        )
        if 都完成:
            结束=树['createdAt']
            for 任务 in 树['tasks']:
                if 任务['updatedAt']>结束:
                    结束=任务['updatedAt']
        else:
            结束=现在
        #元数据记下插件、导出时刻和来源会话
        元数据={
            'plugin':'@deepseek-ai/dsh-timeline',
            'exportedAt':毫秒转UTC的ISO文本带Z(现在),
            'sourceSessionId':会话标识,
            'sourceTreeId':树['id'],
            'treeCreatedAt':毫秒转UTC的ISO文本带Z(树['createdAt']),
            'lastTaskUpdatedAt':毫秒转UTC的ISO文本带Z(_最后更新(树)),
        }
        if 插件版本 is not None:
            元数据['pluginVersion']=插件版本
        #进行中的控制和报告批注不带走，只留普通讨论
        讨论表=[]
        for 笔记 in 批注表:
            if 'control' in 笔记 or 笔记['target']['kind']=='report':
                continue
            if 笔记['target']['tree']!=树['id']:
                continue
            一条={'text':笔记['text'],'createdAt':笔记['createdAt']}
            if 笔记['target']['kind']=='task':
                一条['task']=笔记['target']['task']
            if 笔记['reply'] is not None:
                一条['reply']=笔记['reply']
            讨论表.append(一条)
        #经过时间从创建算到结束；空说明不写进这份数据
        数据={
            'format':'dsh-timeline-tree',
            'version':1,
            'title':树['title'],
            'elapsedMs':max(0,结束-树['createdAt']),
            'metadata':元数据,
            'discussions':讨论表,
        }
        if 树['description']:
            数据['description']=树['description']
        return 检查点(数据,深拷贝(树['tasks']))

    def 到值(自身):
        '给人看的字段。空文本、默认值和没有行为的元数据不写出'
        #先找出还挂着未退出子任务的组
        父级=set()
        for 任务 in 自身.任务表:
            if 任务['status']!='retired':
                父级.add(任务['parent'])
        #组不写状态和默认完成度；空文本、权重 1、空历史都不写出
        任务表=[]
        for 任务 in 自身.任务表:
            一行={'id':任务['id'],'title':任务['title']}
            if 任务['parent'] is not None:
                一行['parent']=任务['parent']
            if 任务['description']:
                一行['description']=任务['description']
            是组=任务['id'] in 父级
            if not 是组 and 任务['status']!='pending':
                一行['status']=任务['status']
            if not 是组 and not (任务['done'][0]==0 and 任务['done'][1]==1):
                一行['done']=list(任务['done'])
            if 任务['timeShare']!=1:
                一行['weight']=任务['timeShare']
            if 任务['note']:
                一行['note']=任务['note']
            if 任务['details']:
                一行['details']=任务['details']
            if 任务['priority'] is not None:
                一行['priority']=任务['priority']
            if len(任务['history'])>0:
                一行['history']=任务['history']
            任务表.append(一行)
        #说明、经过时间和讨论有内容才附上
        结果={
            'format':'dsh-timeline-tree',
            'version':1,
            'title':自身.数据['title'],
            'tasks':任务表,
        }
        if 自身.数据.get('description'):
            结果['description']=自身.数据['description']
        if 自身.数据.get('elapsedMs'):
            结果['elapsedMs']=自身.数据['elapsedMs']
        if 自身.数据.get('discussions'):
            结果['discussions']=自身.数据['discussions']
        return 结果

    def 到文本(自身):
        '编码成同一套有大小限制的读取器还能再导入的文本'
        值=自身.到值()
        if 自身.数据.get('metadata'):
            值['metadata']=自身.数据['metadata']
        文本=编码(值,ensure_ascii=False,indent=2)+'\n'
        if len(文本.encode('utf-8'))>检查点字节:
            raise 时间线错误('时间线检查点超过 2 MiB')
        return 文本

    def 恢复(自身,标识,现在):
        '换一套本地标识。导入时还在进行的叶子等着明确的续作'
        #进行中的叶子先改成暂停，说明空着就写上等待续作
        保存=深拷贝(自身.任务表)
        父级=set()
        for 任务 in 自身.任务表:
            if 任务['status']!='retired':
                父级.add(任务['parent'])
        进行=[]
        for 任务 in 自身.任务表:
            if 任务['id'] not in 父级 and 任务['status']=='active':
                进行.append(任务)
        if len(进行)==0:
            暂停后=保存
        else:
            补丁表=[]
            for 任务 in 进行:
                说明=任务['note']
                if 说明=='':
                    说明='Imported checkpoint; awaiting continuation.'
                补丁表.append({'id':任务['id'],'status':'paused','note':说明})
            暂停后=补任务(保存,补丁表,现在,1000)
        #历史记在暂停之后，创建和更新都改成导入这一刻
        带历史=记录任务历史(保存,暂停后,现在)
        任务表=[]
        for 任务 in 带历史:
            下一=dict(任务)
            下一['createdAt']=现在
            下一['updatedAt']=现在
            任务表.append(下一)
        #讨论按树或任务挂回去；缺的时刻用现在补上
        选中=校验树标识(标识)
        经过=自身.数据.get('elapsedMs')
        if 经过 is None:
            经过=0
        批注表=[]
        for 笔记 in 自身.数据.get('discussions') or []:
            if 笔记.get('task') is None:
                目标={'kind':'tree','tree':选中}
            else:
                目标={'kind':'task','tree':选中,'task':笔记['task']}
            回复=笔记.get('reply')
            if 回复 is None:
                回复值=None
            else:
                回复时刻=回复['createdAt'] if 'createdAt' in 回复 else 现在
                回复值={'text':回复['text'],'createdAt':回复时刻}
            创建=笔记['createdAt'] if 'createdAt' in 笔记 else 现在
            批注表.append({
                'id':新建标识('note'),
                'target':目标,
                'text':笔记['text'],
                'createdAt':创建,
                'reply':回复值,
            })
        #树的创建时刻倒推经过时间，进行中的标识留给续作
        return {
            'tree':{
                'id':选中,
                'title':自身.数据['title'],
                'description':自身.数据.get('description') or '',
                'tasks':任务表,
                'createdAt':max(0,现在-经过),
            },
            'annotations':批注表,
            'resume':[任务['id'] for 任务 in 进行],
        }

    从文本=staticmethod(从文本)
    从值=staticmethod(从值)
    从树=staticmethod(从树)
