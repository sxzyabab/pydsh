'上下文注入正文。按形态画好，读不出字段就退回不透明体'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import code,dd,div,dl,dt,li,p,pre,span,text,ul
lazy from ....ui_基础界面组件 import 结构化块规格,结构化块视图
lazy from ..样式_上下文体 import 样式模块,所有样式

__all__=['正文画法','上下文形态选择','所有样式']

字数上限=20000
条目上限=200


@数据类(frozen=True)
class 正文段:
    '文本与非文本块互斥，且不会同时为空'
    文本:object=None
    非文本块:object=None


@数据类(frozen=True)
class 指令条:
    '一条指令文件变更。摘要 是可选的内容摘要'
    动作:str
    路径:str
    摘要:object=None


@数据类(frozen=True)
class 目录条:
    '目录里的一项。名字与说明都由生产者给出'
    名字:str
    说明:str


@数据类(frozen=True)
class 快照段:
    '快照中的一节。名字与文本都由生产者给出'
    名字:str
    文本:str


@数据类(frozen=True)
class 召回条:
    '一段召回统计。保留与省略都是已给的消息条数'
    标签:str
    保留:object=None
    省略:object=None
    截断:bool=False


@数据类(frozen=True)
class 上下文形态:
    '一轮上下文正文的只读形状。渲染 为 None 表示退回不透明体'
    渲染:object=None
    摘要:object=None
    正文:tuple=()


class 正文构造:
    '上下文正文的文本收窄与分段'
    @staticmethod
    def 是记录(值:object)->bool:
        '普通对象。数组不算'
        return type(值) is dict

    @staticmethod
    def 有界文本(文本:object)->str:
        '超过展示上限就截断并写总数'
        if type(文本) is not str:
            文本='' if 文本 is None else str(文本)
        if len(文本)<=字数上限:
            return 文本
        return 文本[:字数上限]+'\n'+f'… 已截断，共 {len(文本)} 字符'

    @staticmethod
    def 字段值(值:object)->str:
        '字符串原样。数字和布尔转字。其余压成 JSON'
        if type(值) is str:
            文本=值
        elif type(值) in (int,float,bool):
            文本=str(值)
        else:
            文本=json.dumps(值,ensure_ascii=False)
        return 正文构造.有界文本(文本)

    @staticmethod
    def 内容段(内容:object)->tuple:
        '相邻文本并成一段。不认识的块单独留下'
        段=[]
        for 块 in 内容 if type(内容) is list else []:
            if 正文构造.是记录(块) and 'type' in 块 and 块['type']=='text':
                原=块.get('text')
                文=原 if type(原) is str else ''
                if len(段)>0 and 段[-1].文本 is not None:
                    旧=段[-1]
                    段[-1]=正文段(文本=旧.文本+文)
                else:
                    段.append(正文段(文本=文))
            else:
                段.append(正文段(非文本块=块))
        return tuple(段)

    @staticmethod
    def 未知块(内容:object)->list:
        '只留下这份界面不认识的块'
        return [段.非文本块 for 段 in 正文构造.内容段(内容) if 段.非文本块 is not None]

    @staticmethod
    def 截断脚(总:int)->str:
        '截断脚注'
        return f'… 已截断，共 {总} 字符'


class 指令变更读取:
    '指令文件清单的收窄'
    @staticmethod
    def 指令变更(来源:object)->tuple|None:
        '整份都可读才返回。认不出的动作整份作废'
        if not 正文构造.是记录(来源) or 'changes' not in 来源:
            return None
        if type(来源['changes']) is not list:
            return None
        变更=[]
        见过=set()
        for 项 in 来源['changes']:
            if not 正文构造.是记录(项):
                return None
            路径=项.get('path')
            动作=项.get('action')
            if type(路径) is not str or 路径=='':
                return None
            if 动作 not in ('set','replace','remove'):
                return None
            if 路径 in 见过:
                continue
            见过.add(路径)
            摘要=项.get('digest')
            变更.append(指令条(
                动作=动作,
                路径=路径,
                摘要=摘要 if type(摘要) is str else None,
            ))
        if len(变更)==0:
            return None
        return tuple(变更)

    @staticmethod
    def 指令动作键(动作:str,基线:bool)->str:
        '删除、基线载入、新增、更新各用一条文字'
        if 动作=='remove':
            return '已移除'
        if 基线:
            return '已载入'
        if 动作=='set':
            return '已新增'
        return '已更新'


class 目录条目读取:
    '目录与快照节、召回统计的收窄'
    @staticmethod
    def 目录条目(来源:object)->tuple|None:
        '空列表是一份真目录。读不出形状才作废'
        if not 正文构造.是记录(来源) or 'entries' not in 来源:
            return None
        if type(来源['entries']) is not list:
            return None
        条目=[]
        for 项 in 来源['entries']:
            if not 正文构造.是记录(项):
                return None
            名=项.get('name')
            描述=项.get('description')
            if type(名) is not str or 名=='':
                return None
            if type(描述) is not str:
                return None
            条目.append(目录条(名字=名,说明=描述))
        return tuple(条目)

    @staticmethod
    def 快照节(来源:object)->tuple|None:
        '每一节都要有名字和文本'
        if not 正文构造.是记录(来源) or 'sections' not in 来源:
            return None
        if type(来源['sections']) is not list:
            return None
        节=[]
        for 项 in 来源['sections']:
            if not 正文构造.是记录(项):
                return None
            名=项.get('name')
            文=项.get('text')
            if type(名) is not str or 名=='':
                return None
            if type(文) is not str:
                return None
            节.append(快照段(名字=名,文本=文))
        if len(节)==0:
            return None
        return tuple(节)

    @staticmethod
    def 中继发送者(来源:object)->str|None:
        '发送方会话标识'
        if not 正文构造.是记录(来源) or 'senderSessionId' not in 来源:
            return None
        发送=来源['senderSessionId']
        if type(发送) is str and 发送!='':
            return 发送
        return None

    @staticmethod
    def 召回会话(来源:object)->tuple|None:
        '缺保留数、省略数或是否截断，整份作废'
        if not 正文构造.是记录(来源) or 'references' not in 来源:
            return None
        if type(来源['references']) is not list:
            return None
        会话=[]
        #逐项核对标签和三个计数字段，空列表不算召回成功
        for 项 in 来源['references']:
            if not 正文构造.是记录(项):
                return None
            标签=项.get('label')
            保留=项.get('retainedMessages')
            省略=项.get('omittedMessages')
            截断=项.get('truncated')
            if type(标签) is not str or 标签=='':
                return None
            if type(保留) is not int:
                return None
            if type(省略) is not int:
                return None
            if type(截断) is not bool:
                return None
            会话.append(召回条(
                标签=标签,
                保留=保留,
                省略=省略,
                截断=截断,
            ))
        if len(会话)==0:
            return None
        return tuple(会话)

    @staticmethod
    def 须知摘要(来源:object)->str|None:
        '折叠行上的一行说明'
        if not 正文构造.是记录(来源) or 'summary' not in 来源:
            return None
        摘要=来源['summary']
        if type(摘要) is str and 摘要!='':
            return 摘要
        return None


class 正文画法:
    '各形态的正文描述'
    @staticmethod
    def 画未知块(语法:object,文档:object,窗口:object,块:object)->object:
        '一个不认识的块画成 JSON 描述，不需要页面'
        return 结构化块视图(结构化块规格.从份额({
            'label':'未知内容块',
            'payload':块,
            'truncatedLabel':正文构造.截断脚,
        }))

    @staticmethod
    def 画面对模型(语法:object,文档:object,窗口:object,内容:object)->list:
        '按模型收到的顺序画文本和未知块'
        子=[]
        for 段 in 正文构造.内容段(内容):
            if 段.文本 is not None:
                if 段.文本=='':
                    continue
                子.append(pre({
                    'class':'text',
                    'data-dsh-css':样式模块,
                    'data-context-text':'',
                },text(正文构造.有界文本(段.文本))))
            else:
                子.append(正文画法.画未知块(语法,文档,窗口,段.非文本块))
        return 子

    @staticmethod
    def 画来源字段(文档:object,来源:object,已渲染形态:bool)->object:
        'kind 不画。专用正文已经表达 form 时也不再画 form'
        if not 正文构造.是记录(来源):
            return None
        隐藏=('kind','form') if 已渲染形态 else ('kind',)
        行列表=[]
        for 键,值 in 来源.items():
            if 键 in 隐藏:
                continue
            行列表.append(div({
                'class':'field',
                'data-dsh-css':样式模块,
            },
                dt({'class':'fieldKey','data-dsh-css':样式模块},text(str(键))),
                dd({'class':'fieldValue','data-dsh-css':样式模块},
                    text(正文构造.字段值(值))),
            ))
        if len(行列表)==0:
            return None
        return dl({
            'class':'fields',
            'data-dsh-css':样式模块,
            'data-context-fields':'',
        },*行列表)

    @staticmethod
    def 不透明体(语法:object,文档:object,窗口:object,内容:object,来源:object)->list:
        '不认识的形态：模型文本加上来源字段。这里只交描述，不挂样式'
        子=list(正文画法.画面对模型(语法,文档,窗口,内容))
        字段=正文画法.画来源字段(文档,来源,False)
        if 字段 is not None:
            子.append(字段)
        return 子

    @staticmethod
    def 须知体(语法:object,文档:object,窗口:object,内容:object)->list:
        '须知正文就是模型看到的文本。这里只交描述，不挂样式'
        return 正文画法.画面对模型(语法,文档,窗口,内容)

    @staticmethod
    def 画指令(语法:object,文档:object,窗口:object,内容:object,来源:object)->list:
        '文件清单，然后是模型文本'
        变更=指令变更读取.指令变更(来源)
        if 变更 is None:
            return 正文画法.不透明体(语法,文档,窗口,内容,来源)
        基线=正文构造.是记录(来源) and 'baseline' in 来源 and bool(来源['baseline'])
        项列=[]
        for 条 in 变更:
            项属性={'class':'file','data-dsh-css':样式模块}
            if 条.摘要 is not None:
                项属性['title']=条.摘要
            项列.append(li(项属性,
                span({'class':'filePath','data-dsh-css':样式模块},
                    text(条.路径)),
                span({'class':'fileAction','data-dsh-css':样式模块},
                    text(指令变更读取.指令动作键(条.动作,基线))),
            ))
        体=list(正文画法.画面对模型(语法,文档,窗口,内容))
        体.insert(0,ul({
            'class':'files',
            'data-dsh-css':样式模块,
            'data-context-files':'',
        },*项列))
        return 体

    @staticmethod
    def 画目录(语法:object,文档:object,窗口:object,内容:object,来源:object)->list:
        '目录替换模型原文。未知块仍留下'
        条目=目录条目读取.目录条目(来源)
        if 条目 is None:
            return 正文画法.不透明体(语法,文档,窗口,内容,来源)

        #更新标记在条目前；超过上限只展示一段并写剩余条数
        子=[]
        if 正文构造.是记录(来源) and 'update' in 来源 and 来源['update']:
            子.append(p({
                'class':'catalogNotice',
                'data-dsh-css':样式模块,
                'data-context-catalog-update':'',
            },text('替换目录')))
        所示=条目[:条目上限]
        项列=[]
        for 条 in 所示:
            项列.append(li({'class':'entry','data-dsh-css':样式模块},
                code({'class':'entryName','data-dsh-css':样式模块},
                    text(条.名字)),
                span({'class':'entryDescription','data-dsh-css':样式模块},
                    text(条.说明)),
            ))
        子.append(ul({
            'class':'entries',
            'data-dsh-css':样式模块,
            'data-context-entries':'',
        },*项列))
        if len(所示)<len(条目):
            子.append(p({
                'class':'catalogNotice',
                'data-dsh-css':样式模块,
                'data-context-entries-truncated':'',
            },text(f'…还有 {len(条目)-len(所示)} 条')))
        for 块 in 正文构造.未知块(内容):
            子.append(正文画法.画未知块(语法,文档,窗口,块))
        return 子

    @staticmethod
    def 画快照(文档:object,窗口:object,来源:object)->list|None:
        '按生产者切开的节，不再把拼接后的原文再贴一遍'
        节=目录条目读取.快照节(来源)
        if 节 is None:
            return None
        行列表=[]
        for 条 in 节:
            行列表.append(div({'class':'section','data-dsh-css':样式模块},
                dt({'class':'sectionName','data-dsh-css':样式模块},
                    text(条.名字)),
                dd({'class':'sectionText','data-dsh-css':样式模块},
                    text(正文构造.有界文本(条.文本))),
            ))
        return [
            p({
                'class':'catalogNotice',
                'data-dsh-css':样式模块,
                'data-context-snapshot-supersedes':'',
            },text('取代先前的快照')),
            dl({
                'class':'sections',
                'data-dsh-css':样式模块,
                'data-context-sections':'',
            },*行列表),
        ]

    @staticmethod
    def 画中继(语法:object,文档:object,窗口:object,内容:object,来源:object)->list:
        '先写发送方，再写它说的话'
        发送=目录条目读取.中继发送者(来源)
        if 发送 is None:
            return 正文画法.不透明体(语法,文档,窗口,内容,来源)
        体=list(正文画法.画面对模型(语法,文档,窗口,内容))
        体.insert(0,p({
            'class':'relaySender',
            'data-dsh-css':样式模块,
            'data-context-relay-sender':'',
        },text(f'来自会话 {发送}')))
        return 体

    @staticmethod
    def 画召回(语法:object,文档:object,窗口:object,内容:object,来源:object,翻译:可调用|None)->list:
        '先写每段召回留下了多少，再写材料本身'
        会话=目录条目读取.召回会话(来源)
        if 会话 is None:
            return 正文画法.不透明体(语法,文档,窗口,内容,来源)
        项列=[]
        for 条 in 会话:
            项子=[
                span({'class':'recallLabel','data-dsh-css':样式模块},
                    text(条.标签)),
                span({'class':'recallCounts','data-dsh-css':样式模块},
                    text('保留 '+str(条.保留)+' 条 · 省略 '
                        +str(条.省略)+' 条')),
            ]
            if 条.截断:
                项子.append(span({
                    'class':'recallCounts',
                    'data-dsh-css':样式模块,
                },text('已截断')))
            项列.append(li({'class':'recall','data-dsh-css':样式模块},*项子))
        体=list(正文画法.画面对模型(语法,文档,窗口,内容))
        体.insert(0,ul({
            'class':'recalls',
            'data-dsh-css':样式模块,
            'data-context-recalls':'',
        },*项列))
        return 体


class 上下文形态选择:
    '实际画出来的形态。读不出字段就退回不透明'
    @staticmethod
    def 选择上下文体(形态:object,语法:object,文档:object,窗口:object,内容:object,来源:object,翻译:可调用|None)->dict:
        '''实际画出来的形态。读不出字段就退回不透明。
        形态 缺席按不透明；未知形态抛 ValueError。
        返回值保持旧接口的三键字典：rendered、summary、body。
        body 里的每一项都是描述或现成节点，可以整批交给父级。
        '''
        不透明={
            'rendered':None,
            'summary':None,
            'body':正文画法.不透明体(语法,文档,窗口,内容,来源),
        }

        #六种已知形态先核对字段，对上才换 rendered
        if 形态=='instructions':
            if 指令变更读取.指令变更(来源) is None:
                return 不透明
            return {
                'rendered':'instructions',
                'summary':None,
                'body':正文画法.画指令(语法,文档,窗口,内容,来源),
            }
        if 形态=='catalog':
            if 目录条目读取.目录条目(来源) is None:
                return 不透明
            return {
                'rendered':'catalog',
                'summary':None,
                'body':正文画法.画目录(语法,文档,窗口,内容,来源),
            }
        if 形态=='snapshot':
            体=正文画法.画快照(文档,窗口,来源)
            if 体 is None:
                return 不透明
            return {'rendered':'snapshot','summary':None,'body':体}
        if 形态=='notice':
            摘要=目录条目读取.须知摘要(来源)
            if 摘要 is None:
                return 不透明
            return {
                'rendered':'notice',
                'summary':摘要,
                'body':正文画法.须知体(语法,文档,窗口,内容),
            }
        if 形态=='relay':
            if 目录条目读取.中继发送者(来源) is None:
                return 不透明
            return {
                'rendered':'relay',
                'summary':None,
                'body':正文画法.画中继(语法,文档,窗口,内容,来源),
            }
        if 形态=='recall':
            if 目录条目读取.召回会话(来源) is None:
                return 不透明
            return {
                'rendered':'recall',
                'summary':None,
                'body':正文画法.画召回(语法,文档,窗口,内容,来源,翻译),
            }
        if 形态 is None:
            return 不透明
        raise ValueError('unreachable context form: '+str(形态))

