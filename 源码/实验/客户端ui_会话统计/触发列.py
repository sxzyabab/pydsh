'统计表的触发与执行列：来源标签、图片丸、工具丸'
import re
from pywebbridge.元素 import button,div,img,span,td
from .格式 import 格式字符,格式词数
from .用量 import 是数
from .样式_统计 import 样式模块
from .表格件 import 数量小字,拦住,色调类名

__all__=[
    '触发标签','触发正文','图片名','放图片丸','放触发','回答预览',
    '调用分组','放工具量','放步执行','放轮执行',
]

团队框=re.compile(r'^Team message from ')
智能体框=re.compile(r'^Agent \S+ sent a message:')
子代理框=re.compile(r'^Background subagent \S+ finished')
团队去框=re.compile(r'^Team message from [^:]+:\s*')
智能体去框=re.compile(r'^Agent \S+ sent a message:\s*')
子代理去框=re.compile(r'^Background subagent \S+ finished\s*')


def 触发标签(文本,来源):
    '具体唤醒框的标签，否则用来源种类'
    if 团队框.search(文本 or ''):
        return '团队消息'
    if 来源=='subagent-settled' and 子代理框.search(文本 or ''):
        return '子代理完成'
    if 来源=='agent-message' and 智能体框.search(文本 or ''):
        return '智能体消息'
    对照表={
        'agent-message':'智能体消息',
        'team-message':'团队消息',
        'subagent-settled':'子代理完成',
        'schedule':'定时触发',
        'webhook':'Webhook',
        'tool-jobs':'后台任务',
        'cordis-host-runner':'插件触发',
        'goal':'目标轮次',
        'runtime-context':'上下文唤醒',
        'time-context':'上下文唤醒',
    }
    return 对照表.get(来源,'自动触发')


def 触发正文(文本):
    '去掉传输框，只留消息正文'
    文=文本 or ''
    文=团队去框.sub('',文)
    文=智能体去框.sub('',文)
    文=子代理去框.sub('',文)
    return 文


def 图片名(附件,序号,总数):
    '有记录名用记录名，否则用序号'
    if isinstance(附件,dict) and 附件.get('name'):
        return 附件['name']
    return f'第 {序号} 张图'


def 放图片丸(回合,交互):
    '张数标签与缩略图预览。状态在组件上，这里只把这一轮画成描述'
    #按加载状态写丸上的字
    图片=回合.get('promptImages') or []
    if len(图片)==0:
        return []
    状态=交互['图片状态']
    第一=图片[0]
    if 状态['状']=='loading':
        丸文='图片加载中…'
    elif 状态['状']=='failed':
        丸文='图片加载失败'
    else:
        丸文=f'{len(图片)} 张图'

    def 点击_图片丸(事件=None):
        '点击_图片丸子打开第一张的大图'
        拦住(事件)
        交互['点击_图片丸'](第一,图片名(第一,1,len(图片)))

    def 进入(事件=None):
        '悬停后才展开预览'
        交互['进入']()

    def 离开(事件=None):
        '离开后收起预览'
        交互['离开']()

    钮属性={
        'data-dsh-css':样式模块,
        'class':'triggerPill imagePill',
        'type':'button',
        'data-state':状态['状'],
        'title':'悬停或聚焦预览这一轮的图片，点击查看大图',
        '被点击时':点击_图片丸,
    }
    if 交互['可悬停']:
        钮属性['鼠标进入时']=进入
        钮属性['鼠标离开时']=离开
    钮=button(钮属性,丸文)
    #不能悬停就只留丸；能悬停再挂预览
    if not 交互['可悬停']:
        return [钮]
    预览属性={
        'data-dsh-css':样式模块,
        'class':'imagePreview',
        'role':'group',
        'aria-label':'图片预览',
        '鼠标进入时':进入,
        '鼠标离开时':离开,
    }
    if len(图片)==1:
        预览属性['data-single']='true'
    if not 状态['预览开']:
        预览属性['hidden']=''
    预览子=[]
    if 状态['预览开']:
        加载=交互['加载图']
        for 序,附件 in enumerate(图片,1):
            名=图片名(附件,序,len(图片))
            try:
                地址=加载(附件)#宿主给的图片地址
            except Exception:
                子=[span({'data-dsh-css':样式模块},'图片加载失败')]

                def 重试(事件=None):
                    '重试这一张'
                    拦住(事件)
                    交互['重试']()

                子.append(button(
                    {'data-dsh-css':样式模块,'class':'chip','type':'button','被点击时':重试},
                    '重试',
                ))
                预览子.append(span(
                    {
                        'data-dsh-css':样式模块,
                        'class':'imageThumbStatus',
                        'data-state':'failed',
                    },
                    *子,
                ))
                continue
            打开文=f'查看第 {序} 张图（共 {len(图片)} 张）'

            def 点击_缩略图(事件=None,地址=地址,名=名):
                '点缩略图看大图'
                拦住(事件)
                交互['点击_缩略图'](地址,名)

            预览子.append(button(
                {
                    'data-dsh-css':样式模块,
                    'class':'imageThumb',
                    'type':'button',
                    'aria-label':打开文,
                    'title':打开文,
                    '被点击时':点击_缩略图,
                },
                img({'src':地址,'alt':名}),
            ))
    return [钮,div(预览属性,*预览子)]


def 放触发(回合,交互):
    '这一轮是怎么开始的'
    来源=回合.get('promptSource')
    原文=回合.get('prompt') or ''
    if 来源 is not None and 来源!='user':
        底=触发标签(原文,来源)
        发送=回合.get('promptSender')
        标签=底 if 发送 is None else 底+' · '+发送
        夹子=[span({'data-dsh-css':样式模块,'class':'triggerPill'},标签)]
        夹子.extend(放图片丸(回合,交互))
        正文=触发正文(原文)
        if 正文!='':
            夹子.append(span({'data-dsh-css':样式模块,'class':'promptText'},正文))
        return td(
            {'data-dsh-css':样式模块,'class':'promptCellTurn','title':标签 if 原文=='' else 原文},
            span({'data-dsh-css':样式模块,'class':'promptClip'},*夹子),
        )
    if 回合.get('prompt') is None or 回合.get('prompt')=='':
        图片=回合.get('promptImages') or []
        if len(图片)==0:
            return td({'data-dsh-css':样式模块,'class':'promptCellTurn'})
        return td(
            {'data-dsh-css':样式模块,'class':'promptCellTurn','title':f'{len(图片)} 张图'},
            *放图片丸(回合,交互),
        )
    子=[span({'data-dsh-css':样式模块,'class':'promptText'},回合['prompt'])]
    子.extend(放图片丸(回合,交互))
    return td(
        {'data-dsh-css':样式模块,'class':'promptCellTurn','title':回合['prompt']},
        *子,
    )


def 回答预览(回答):
    '执行列里回答的第一行'
    if not isinstance(回答,str):
        return None
    首行=''
    for 段 in 回答.split('\n'):
        if 段.strip()!='':
            首行=段
            break
    if 首行.strip()=='':
        return None
    return span(
        {'data-dsh-css':样式模块,'class':'answerPreview','title':回答},
        ' · '+首行.strip(),
    )


def 调用分组(调用列):
    '同名同目标并成一组，次数才表示同一目标做了几次'
    组={}
    序=[]
    for 调用 in 调用列 or []:
        键=str(调用.get('name') or '')+'\u0000'+str(调用.get('hint') or '')
        if 键 not in 组:
            组[键]={'key':键,'name':调用.get('name'),'hint':调用.get('hint'),'calls':[]}
            序.append(键)
        组[键]['calls'].append(调用)
    return [组[键] for 键 in 序]


def 放工具量(名称,调用列):
    '一组调用后面的行数、改动或字符'
    #read 把各次行数加总，没有行数就不显示
    if 名称=='read':
        合计行数=0
        for 调用 in 调用列:
            if 是数(调用.get('lines')):
                合计行数=合计行数+调用['lines']
        if 合计行数<=0:
            return None
        return 数量小字(
            ' '+f'{格式词数(合计行数)} 行',
        )
    #改写类分开累加增行和删行，两边都是零就不显示
    if 名称 in ('edit','write','apply_patch'):
        增=0
        删=0
        for 调用 in 调用列:
            if 是数(调用.get('added')):
                增=增+调用['added']
            if 是数(调用.get('removed')):
                删=删+调用['removed']
        if 增==0 and 删==0:
            return None
        子=[' ']
        if 增>0:
            加文='+'+格式词数(增)+('' if 删>0 else ' '+'行')
            子.append(span({'data-dsh-css':样式模块,'class':'added'},加文))
        if 增>0 and 删>0:
            子.append(' ')
        if 删>0:
            减文='−'+格式词数(删)+('' if 增>0 else ' '+'行')
            子.append(span({'data-dsh-css':样式模块,'class':'removed'},减文))
        return 数量小字(*子)
    #其余工具只在有字符数时显示
    字符=0
    for 调用 in 调用列:
        if 是数(调用.get('chars')):
            字符=字符+调用['chars']
    if 字符>0:
        return 数量小字(
            ' '+f'{格式字符(字符)} 字符',
        )
    return None


def 放步执行(步骤):
    '这一步调用了什么'
    #有失败先放失败丸；这一步没有工具就用回答或状态文案
    夹子=[]
    if (步骤.get('toolErrors') or 0)>0:
        夹子.append(span(
            {'data-dsh-css':样式模块,'class':'failPill','title':f'该步有 {步骤["toolErrors"]} 次工具调用返回错误结果'},
            f'失败 {步骤["toolErrors"]}',
        ))
    if len(步骤.get('tools') or [])==0:
        if 步骤.get('running') is True:
            文='生成中'
        elif 步骤.get('aborted') is True:
            文='中断'
        else:
            文='回答'
        夹子.append(文)
        预览=回答预览(步骤.get('answer'))
        if 预览 is not None:
            夹子.append(预览)
        return td(
            {'data-dsh-css':样式模块,'class':'stepDid'},
            span({'data-dsh-css':样式模块,'class':'didClip'},*夹子),
        )
    #同名调用并成最多三组，带次数、目标和量
    组=调用分组(步骤.get('calls'))[:3]
    已列=0
    序=0
    for 组项 in 组:
        已列=已列+len(组项['calls'])
        if 序>0:
            夹子.append(span({'data-dsh-css':样式模块,'class':'didSep'},'·'))
        夹子.append(span(
            {'data-dsh-css':样式模块,'class':'toolName '+色调类名(组项['name'])},
            组项['name'] if 组项['name'] is not None else '?',
        ))
        if len(组项['calls'])>1:
            夹子.append(span({'data-dsh-css':样式模块,'class':'countBadge'},'×'+str(len(组项['calls']))))
        if 组项['hint'] is not None:
            夹子.append(span({'data-dsh-css':样式模块,'class':'didHint'},' '+组项['hint']))
        if 组项['name'] is not None:
            量=放工具量(组项['name'],组项['calls'])
            if 量 is not None:
                夹子.append(量)
        序=序+1
    #工具表上的总次数多于已列出的，补上还没画出的次数
    总次=0
    for 条目 in 步骤.get('tools') or []:
        总次=总次+(条目.get('count') or 0)
    if 总次>已列:
        夹子.append(span(
            {'data-dsh-css':样式模块,'class':'didHint'},
            ' '+f'还有 {总次-已列} 次调用',
        ))
    return td(
        {'data-dsh-css':样式模块,'class':'stepDid'},
        span({'data-dsh-css':样式模块,'class':'didClip'},*夹子),
    )


def 放轮执行(回合):
    '这一轮的工具丸和构成条'
    #没有工具时只放状态或回答的第一行
    if len(回合.get('tools') or [])==0:
        if 回合.get('running') is True:
            文='生成中'
        elif 回合.get('aborted') is True:
            文='中断'
        else:
            文='回答'
        属性={'data-dsh-css':样式模块,'class':'turnDid'}
        if 回合.get('answer') is not None:
            属性['title']=回合['answer']
        夹子=[文]
        预览=回答预览(回合.get('answer'))
        if 预览 is not None:
            夹子.append(预览)
        return td(属性,span({'data-dsh-css':样式模块,'class':'didClip'},*夹子))
    #失败丸和前三个工具丸先排好，多出来的并成其他
    总次=0
    名列=[]
    for 条目 in 回合.get('tools') or []:
        总次=总次+(条目.get('count') or 0)
        名列.append(str(条目.get('name'))+' ×'+str(条目.get('count')))
    丸子=[]
    if (回合.get('toolErrors') or 0)>0:
        丸子.append(span(
            {'data-dsh-css':样式模块,'class':'failPill','title':f'该步有 {回合["toolErrors"]} 次工具调用返回错误结果'},
            f'失败 {回合["toolErrors"]}',
        ))
    for 条目 in (回合.get('tools') or [])[:3]:
        丸子.append(span(
            {'data-dsh-css':样式模块,'class':'pill','title':f'共调用 {条目.get("count")} 次：{条目.get("name")}'},
            span({'data-dsh-css':样式模块,'class':'dot '+色调类名(条目.get('name'))}),
            str(条目.get('name'))+' ×'+str(条目.get('count')),
        ))
    if len(回合.get('tools') or [])>3:
        丸子.append(span(
            {'data-dsh-css':样式模块,'class':'pill pillMuted'},
            f'其他 {len(回合["tools"])-3} 项',
        ))
    if (回合.get('toolOutput') or 0)>0:
        丸子.append(span(
            {'data-dsh-css':样式模块,'class':'pill pillMuted','title':f'本步工具输出合计 {格式词数(回合["toolOutput"])} 字符，会进入下一步的上下文'},
            f'→ {格式字符(回合["toolOutput"])} 字符',
        ))
    #构成条按各工具次数拉伸
    段节点=[]
    for 条目 in 回合.get('tools') or []:
        段节点.append(span(
            {'data-dsh-css':样式模块,'class':'mixSegment '+色调类名(条目.get('name'))},
            样式={'弹性增长':str(条目.get('count') or 0)},
        ))
    return td(
        {'data-dsh-css':样式模块,'class':'turnDid','title':f'共调用 {总次} 次：{" · ".join(名列)}'},
        div({'data-dsh-css':样式模块,'class':'pills'},*丸子),
        div({'data-dsh-css':样式模块,'class':'mix'},*段节点),
    )
