'可带走的任务树。和会话存储、插件版本无关，写之前先把整张图校验完'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类,replace as 替换
lazy from ....工具.时间 import 时间文本工具
lazy from ..记录.记录 import 记录工具,检查点字节,状态表,优先级表
lazy from ..记录.校验任务 import 任务校验工具,任务修订,时间线任务
lazy from .任务 import 任务图工具
lazy from .历史 import 任务历史工具
lazy from ..异常 import 记录无效,时间线错误
if 仅类型检查:
    from ..记录.校验批注 import 时间线批注

__all__=['检查点回复','检查点讨论','检查点任务','检查点']

解码=json.loads
编码=json.dumps


@数据类(frozen=True)
class 检查点回复:
    '检查点讨论里的一条模型回复'
    文本: str
    创建时刻: object=None

    @staticmethod
    def 从字典(值:object)->检查点回复:
        '校验检查点文件里的回复对象'
        if not isinstance(值,dict):
            raise 记录无效('回复必须是对象')
        回复文本=值.get('text')
        if not isinstance(回复文本,str) or len(回复文本.strip())<1:
            raise 记录无效('回复正文不合法')
        创建=None
        if 'createdAt' in 值 and 值['createdAt'] is not None:
            创建=任务校验工具.校验时间戳(值['createdAt'])
        return 检查点回复(回复文本.strip(),创建)

    def 到字典(自身)->dict:
        '写回检查点文件的回复对象'
        结果={'text':自身.文本}
        if 自身.创建时刻 is not None:
            结果['createdAt']=自身.创建时刻
        return 结果


@数据类(frozen=True)
class 检查点讨论:
    '检查点里的一条普通讨论，可指向任务'
    任务标识: object
    文本: str
    创建时刻: object
    回复: object
    包含空字段: bool=True

    @staticmethod
    def 从字典(值:object)->检查点讨论:
        '校验检查点文件里的讨论对象'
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
        任务标识=None
        if 'task' in 值 and 值['task'] is not None:
            任务标识=任务校验工具.校验任务标识(值['task'])
        创建时刻=None
        if 'createdAt' in 值 and 值['createdAt'] is not None:
            创建时刻=任务校验工具.校验时间戳(值['createdAt'])
        回复=None
        if 'reply' in 值 and 值['reply'] is not None:
            回复=检查点回复.从字典(值['reply'])
        return 检查点讨论(任务标识,文本,创建时刻,回复,True)

    @staticmethod
    def 从批注(笔记:时间线批注)->检查点讨论:
        '从已确认的讨论导出一条检查点讨论，空字段保持省略'
        任务标识=None
        if 笔记.目标.种类=='task':
            任务标识=笔记.目标.任务
        回复=None
        if 笔记.回复 is not None:
            回复=检查点回复(笔记.回复.文本,笔记.回复.创建时刻)
        return 检查点讨论(任务标识,笔记.文本,笔记.创建时刻,回复,False)

    def 到字典(自身)->dict:
        '写回检查点文件的讨论对象'
        if 自身.包含空字段:
            return {
                'task':自身.任务标识,
                'text':自身.文本,
                'createdAt':自身.创建时刻,
                'reply':None if 自身.回复 is None else 自身.回复.到字典(),
            }
        结果={'text':自身.文本,'createdAt':自身.创建时刻}
        if 自身.任务标识 is not None:
            结果['task']=自身.任务标识
        if 自身.回复 is not None:
            结果['reply']=自身.回复.到字典()
        return 结果


@数据类(frozen=True)
class 检查点任务:
    '检查点里的一条完整任务记录，导入恢复时可直接落回线路字段'
    标识: str
    父级: object
    标题: object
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
    def 从任务(任务:时间线任务)->检查点任务:
        '把进程内任务收成检查点任务'
        return 检查点任务(
            任务.标识,
            任务.父级,
            任务.标题,
            任务.说明,
            任务.状态,
            任务.完成,
            任务.时间份额,
            任务.剩余,
            任务.模式,
            任务.笔记,
            任务.详情,
            任务.优先级,
            任务.历史,
            任务.创建时刻,
            任务.更新时刻,
        )

    def 到任务字典(自身)->dict:
        '写回会话记录里的完整任务对象'
        return {
            'id':自身.标识,
            'parent':自身.父级,
            'title':自身.标题,
            'description':自身.说明,
            'status':自身.状态,
            'done':list(自身.完成),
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


@数据类(frozen=True)
class 检查点:
    '一份版本 1 的计划。空文本、默认值和没有用的元数据在导出时丢掉'
    标题: object
    说明: str
    经过毫秒: object
    任务表: tuple
    讨论表: tuple
    元数据文本: str=''

    @staticmethod
    def 从文本(文本:str)->检查点:
        '按 UTF-8 字节限制读完，再校验整张任务图'
        if len(文本.encode('utf-8'))>检查点字节:
            raise 时间线错误('时间线检查点超过 2 MiB')
        try:
            值=解码(文本)
        except json.JSONDecodeError as 错误:
            raise 时间线错误('时间线检查点不是 JSON') from 错误
        return 检查点.从值(值)

    @staticmethod
    def 从值(值:object)->检查点:
        '文件里的值和任务编辑走同一套图和进度检查'
        try:
            数据=检查点.校验文件(值)
        except 记录无效 as 错误:
            raise 时间线错误('时间线检查点不合法：'+str(错误)) from 错误
        元数据={}
        补丁表=[]
        for 补丁,优先级,历史 in 数据['任务列表']:
            元数据[补丁['id']]=(优先级,历史)
            补丁表.append(补丁)
        if len(补丁表)==0:
            任务表=()
        else:
            try:
                运行时表=任务图工具.补任务((),补丁表,0,1000,'checkpoint')
            except 记录无效 as 错误:
                raise 时间线错误('时间线检查点不合法：'+str(错误)) from 错误
            任务列表=[]
            for 任务 in 运行时表:
                优先级,历史=元数据[任务.标识]
                任务列表.append(替换(检查点任务.从任务(任务),优先级=优先级,历史=历史))
            任务表=tuple(任务列表)
        标识集={任务.标识 for 任务 in 任务表}
        for 讨论 in 数据['讨论表']:
            if 讨论.任务标识 is not None and 讨论.任务标识 not in 标识集:
                raise 时间线错误('时间线检查点的讨论指向了未知任务')
        return 检查点(
            数据['标题'],数据['说明'],数据['经过毫秒'],任务表,数据['讨论表'],数据['元数据文本'])

    @staticmethod
    def 校验文件(值:object)->dict:
        '检查点文件。任务和讨论都有上限'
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
        if not isinstance(值.get('tasks'),list) or len(值['tasks'])>1000:
            raise 记录无效('任务数量超出 1000')
        任务列表=[]
        for 项 in 值['tasks']:
            任务列表.append(检查点.校验文件任务(项))
        讨论表=[]
        if 'discussions' in 值 and 值['discussions'] is not None:
            if not isinstance(值['discussions'],list) or len(值['discussions'])>10000:
                raise 记录无效('讨论数量超出 10000')
            for 项 in 值['discussions']:
                讨论表.append(检查点讨论.从字典(项))
        元数据文本=''
        if 'metadata' in 值 and 值['metadata'] is not None:
            if not isinstance(值['metadata'],dict):
                raise 记录无效('元数据必须是对象')
            if len(值['metadata'])>0:
                元数据文本=编码(值['metadata'],ensure_ascii=False,sort_keys=True)
        return {
            '标题':值['title'].strip(),
            '说明':说明,
            '经过毫秒':经过,
            '任务列表':任务列表,
            '讨论表':tuple(讨论表),
            '元数据文本':元数据文本,
        }

    @staticmethod
    def 校验文件任务(值:object)->tuple:
        '文件里的任务。状态和完成度都可以省略'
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
            父=None if 值['parent'] is None else 任务校验工具.校验任务标识(值['parent'])
        状态=值.get('status')
        if 状态 is not None and 状态 not in 状态表:
            raise 记录无效('任务状态不合法')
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
                历史.append(任务校验工具.校验修订(项))
        标识=任务校验工具.校验任务标识(值.get('id'))
        标题=值.get('title')
        说明=值.get('description') or ''
        笔记=值.get('note') or ''
        详情=值.get('details') or ''
        补丁={'id':标识,'title':标题}
        if 父 is not None:
            补丁['parent']=父
        if 说明!='':
            补丁['description']=说明
        if 状态 is not None:
            补丁['status']=状态
        if 完成 is not None:
            补丁['done']=list(完成)
        if 权重 is not None:
            补丁['timeShare']=权重
        if 笔记!='':
            补丁['note']=笔记
        if 详情!='':
            补丁['details']=详情
        return 补丁,优先级,tuple(历史)

    @staticmethod
    def 从树(树:dict,批注表:list,现在:int,会话标识:str,插件版本:str|None=None)->检查点:
        '导出已经确认的树和普通讨论。进行中的请求不带走'
        都完成=all(
            任务.状态=='done' or 任务.状态=='retired' for 任务 in 树['tasks']
        )
        if 都完成:
            结束=树['createdAt']
            for 任务 in 树['tasks']:
                if 任务.更新时刻>结束:
                    结束=任务.更新时刻
        else:
            结束=现在
        元数据={
            'plugin':'@deepseek-ai/dsh-timeline',
            'exportedAt':时间文本工具.毫秒转Z结尾文本(现在),
            'sourceSessionId':会话标识,
            'sourceTreeId':树['id'],
            'treeCreatedAt':时间文本工具.毫秒转Z结尾文本(树['createdAt']),
            'lastTaskUpdatedAt':时间文本工具.毫秒转Z结尾文本(检查点.计算最后更新(树)),
        }
        if 插件版本 is not None:
            元数据['pluginVersion']=插件版本
        讨论表=[]
        for 笔记 in 批注表:
            if 笔记.控制 is not None or 笔记.目标.种类=='report':
                continue
            if 笔记.目标.树!=树['id']:
                continue
            讨论表.append(检查点讨论.从批注(笔记))
        任务表=tuple(检查点任务.从任务(任务) for 任务 in 树['tasks'])
        return 检查点(
            树['title'],
            树['description'],
            max(0,结束-树['createdAt']),
            任务表,
            tuple(讨论表),
            编码(元数据,ensure_ascii=False,sort_keys=True),
        )

    @staticmethod
    def 计算最后更新(树:dict)->int|float:
        '没有任务时用树的创建时间'
        时刻=树['createdAt']
        for 任务 in 树['tasks']:
            if 任务.更新时刻>时刻:
                时刻=任务.更新时刻
        return 时刻

    def 到值(自身)->dict:
        '给人看的字段。空文本、默认值和没有行为的元数据不写出'
        父级=set()
        for 任务 in 自身.任务表:
            if 任务.状态!='retired':
                父级.add(任务.父级)
        任务表=[]
        for 任务 in 自身.任务表:
            一行={'id':任务.标识,'title':任务.标题}
            if 任务.父级 is not None:
                一行['parent']=任务.父级
            if 任务.说明:
                一行['description']=任务.说明
            是组=任务.标识 in 父级
            if not 是组 and 任务.状态!='pending':
                一行['status']=任务.状态
            if not 是组 and not (任务.完成[0]==0 and 任务.完成[1]==1):
                一行['done']=list(任务.完成)
            if 任务.时间份额!=1:
                一行['weight']=任务.时间份额
            if 任务.笔记:
                一行['note']=任务.笔记
            if 任务.详情:
                一行['details']=任务.详情
            if 任务.优先级 is not None:
                一行['priority']=任务.优先级
            if len(任务.历史)>0:
                一行['history']=[修订.到字典() for 修订 in 任务.历史]
            任务表.append(一行)
        结果={
            'format':'dsh-timeline-tree',
            'version':1,
            'title':自身.标题,
            'tasks':任务表,
        }
        if 自身.说明:
            结果['description']=自身.说明
        if 自身.经过毫秒:
            结果['elapsedMs']=自身.经过毫秒
        if len(自身.讨论表)>0:
            结果['discussions']=[讨论.到字典() for 讨论 in 自身.讨论表]
        return 结果

    def 到文本(自身)->str:
        '编码成同一套有大小限制的读取器还能再导入的文本'
        值=自身.到值()
        if 自身.元数据文本!='':
            值['metadata']=解码(自身.元数据文本)
        文本=编码(值,ensure_ascii=False,indent=2)+'\n'
        if len(文本.encode('utf-8'))>检查点字节:
            raise 时间线错误('时间线检查点超过 2 MiB')
        return 文本

    def 恢复(自身,标识:str,现在:int)->dict:
        '换一套本地标识。导入时还在进行的叶子等着明确的续作'
        原任务表=[时间线任务.从原始(任务.到任务字典()) for 任务 in 自身.任务表]
        父级=set()
        for 任务 in 自身.任务表:
            if 任务.状态!='retired':
                父级.add(任务.父级)
        进行=[]
        for 任务 in 自身.任务表:
            if 任务.标识 not in 父级 and 任务.状态=='active':
                进行.append(任务)
        if len(进行)==0:
            暂停后=原任务表
        else:
            补丁表=[]
            for 任务 in 进行:
                说明=任务.笔记
                if 说明=='':
                    说明='Imported checkpoint; awaiting continuation.'
                补丁表.append({'id':任务.标识,'status':'paused','note':说明})
            暂停后=任务图工具.补任务(原任务表,补丁表,现在,1000)
        带历史=任务历史工具.记录任务历史(原任务表,暂停后,现在)
        任务表=[]
        for 任务 in 带历史:
            任务表.append(替换(任务,创建时刻=现在,更新时刻=现在).转字典())
        选中=任务校验工具.校验树标识(标识)
        经过=自身.经过毫秒
        if 经过 is None:
            经过=0
        批注表=[]
        for 笔记 in 自身.讨论表:
            if 笔记.任务标识 is None:
                目标={'kind':'tree','tree':选中}
            else:
                目标={'kind':'task','tree':选中,'task':笔记.任务标识}
            if 笔记.回复 is None:
                回复值=None
            else:
                回复时刻=笔记.回复.创建时刻 if 笔记.回复.创建时刻 is not None else 现在
                回复值={'text':笔记.回复.文本,'createdAt':回复时刻}
            创建=笔记.创建时刻 if 笔记.创建时刻 is not None else 现在
            批注表.append({
                'id':记录工具.新建标识('note'),
                'target':目标,
                'text':笔记.文本,
                'createdAt':创建,
                'reply':回复值,
            })
        return {
            'tree':{
                'id':选中,
                'title':自身.标题,
                'description':自身.说明,
                'tasks':任务表,
                'createdAt':max(0,现在-经过),
            },
            'annotations':批注表,
            'resume':[任务.标识 for 任务 in 进行],
        }
