'统计表：轮次、步骤、事件行与页脚合计'
from pywebbridge.元素 import button,div,section,span,td,tr
from .合计 import 合计字典
from .折叠 import 调用上限
from .汇总 import 回合上下文
from .用量 import 是数
from .格式 import (
    破折号,格式字符,格式时钟,格式词数,格式毫秒,格式日期,格式日期毫秒,
    格式短日期,格式步时钟,
)
from .样式_统计 import 样式模块
from .表格件 import (
    总列数,空块,块元,步骤钟,拦住,色调类名,
    放上下文,放数值,度量格,放时间,放状态,总跨度,
)
from .工具详情 import 放调用块
from .触发列 import 放触发,放步执行,放轮执行

__all__=[
    '步上限','步间隔下限','图片预览延迟','复制反馈毫秒','空步视图',
    '建视图状态','默认展开','步骤切片','放详情','放事件行','放压缩行',
    '放更多','放步骤','放轮次','放合计',
]

步上限=24
步间隔下限=1000
图片预览延迟=200
复制反馈毫秒=1200
空步视图={}


def 建视图状态():
    '跟着最新一轮展开。合计、事件和上下文增量默认关着'
    return {
        'mode':'newest',
        'openTurns':{},
        'stepViews':{},
        'showTotals':False,
        'showEvents':False,
        'showContextDelta':False,
        'contextMode':'latest',
    }


def 默认展开(模式,回合号,最新):
    '用户没点过的轮次：全部、全不，或只开最新一轮'
    if 模式=='all':
        return True
    if 模式=='none':
        return False
    return 回合号==最新


def 步骤切片(回合,状态):
    '先按工具筛，再取最新若干步'
    筛选=状态.get('filter')
    if 筛选 is None:
        池=list(回合.get('steps') or [])
    else:
        池=[]
        for 步骤 in 回合.get('steps') or []:
            if any(条目.get('name')==筛选 for 条目 in 步骤.get('tools') or []):
                池.append(步骤)
    if 状态.get('mode')=='all':
        return {'pool':池,'shown':池}
    return {'pool':池,'shown':池[-步上限:]}


def 步间隔(回合):
    '一步开始距上一步结束。不足一秒的调度噪声不记'
    间隔={}
    上一结束=None
    for 步骤 in 回合.get('steps') or []:
        开始=步骤.get('startTime')
        if 是数(上一结束) and 是数(开始) and 开始>上一结束:
            间隔[步骤.get('step')]=开始-上一结束
        if 是数(步骤.get('endTime')):
            上一结束=步骤['endTime']
    return 间隔


def 上下文增量(回合):
    '相对同轮上一个已测上下文'
    增量={}
    先前=None
    for 步骤 in 回合.get('steps') or []:
        if not 是数(步骤.get('context')):
            continue
        if 是数(先前) and 步骤['context']!=先前:
            增量[步骤.get('step')]=步骤['context']-先前
        先前=步骤['context']
    return 增量


def 放详情(步骤,状态,改状态,交互,回答根):
    '回答正文和这一步列出的调用'
    #有回答正文就先放回答区
    单元子=[]
    回答=步骤.get('answerBody')
    if isinstance(回答,str):
        区子=[
            div(
                {'data-dsh-css':样式模块,'class':'detailHead'},
                span({'data-dsh-css':样式模块,'class':'detailTitle'},'回答'),
                块元(
                    ' · '+f'{格式词数(len(回答))} 字符',
                ),
            ),
        ]
        体子=[]
        if 回答根 != None:
            体子.append(回答根)
        区子.append(div({'data-dsh-css':样式模块,'class':'answerBody'},*体子))
        if 步骤.get('answerTruncated') is True:
            区子.append(空块(
                '回答过长，仅展示前 16,000 字符',
            ))
        单元子.append(section({'data-dsh-css':样式模块,'class':'answerSection'},*区子))
    #再列出这一步的调用；超出上限的次数记成隐藏
    调用=步骤.get('calls') or []
    总次=0
    for 条目 in 步骤.get('tools') or []:
        总次=总次+(条目.get('count') or 0)
    if 总次==0:
        总次=len(调用)
    隐藏=max(0,总次-len(调用))
    if len(调用)>0 or 隐藏>0:
        头子=[span(
            {'data-dsh-css':样式模块,'class':'detailTitle'},
            f'{总次} 次工具调用',
        )]
        字符=0
        for 条目 in 调用:
            if 是数(条目.get('chars')):
                字符=字符+条目['chars']
        if 字符>0:
            头子.append(块元(
                ' · '+f'{格式词数(字符)} 字符',
            ))
        换行=状态.get('wrap') is True

        def 点击_切换按钮(事件=None):
            '切换长行是否换行'
            拦住(事件)
            改状态({'wrap':not 换行})

        头子.append(span({'data-dsh-css':样式模块,'class':'detailActions'},button(
            {
                'data-dsh-css':样式模块,
                'class':'chipOn' if 换行 else 'chip',
                'type':'button',
                'title':'长行换行显示，不出现横向滚动',
                'aria-pressed':'true' if 换行 else 'false',
                '被点击时':点击_切换按钮,
            },
            '换行',
        )))
        单元子.append(div({'data-dsh-css':样式模块,'class':'detailHead'},*头子))
        原始表=状态.get('raw') or {}
        for 条目 in 调用:
            标识=条目.get('callId')

            def 切(标识=标识,原始表=原始表):
                '翻转这一次调用的原始视图'
                下=dict(原始表)
                下[标识]=原始表.get(标识) is not True
                改状态({'raw':下})

            单元子.append(放调用块(
                条目,换行,原始表.get(标识) is True,切,交互,
            ))
        if 隐藏>0:
            单元子.append(空块(
                f'还有 {隐藏} 次调用没有列出（一步最多列 {调用上限} 次）',
            ))
    return tr(
        {'data-dsh-css':样式模块},
        td({'data-dsh-css':样式模块,'class':'detailCell','colspan':总列数},*单元子),
    )


def 事件名(种类):
    '事件种类的可见名'
    if 种类=='request-header':
        return '请求头'
    if 种类=='system-prompt':
        return '系统提示词'
    if 种类=='tool-set':
        return '工具集变更'
    if 种类=='context-prune':
        return '上下文裁剪'
    if 种类=='request-context':
        return '路由能力'
    if 种类=='model-retry':
        return '模型重试'
    if 种类=='model-attempt':
        return '模型尝试'
    if 种类=='context-refresh':
        return '上下文刷新'
    if 种类=='approval':
        return '审批'
    return ''


def 事件原因(原因):
    '请求头原因'
    if 原因=='initial':
        return '初始'
    if 原因=='resume':
        return '恢复'
    if 原因=='change':
        return '变更'
    if 原因=='series':
        return '新序列'
    return '' if 原因 is None else 原因


def 事件动作(动作):
    '系统提示词的追加、替换或清空'
    if 动作=='append':
        return '追加'
    if 动作=='replace':
        return '替换'
    if 动作=='clear':
        return '清空'
    return ''


def 事件来源(来源):
    '上下文刷新从哪来'
    if 来源=='runtime-context':
        return '运行时上下文'
    if 来源=='time-context':
        return '时间上下文'
    return '' if 来源 is None else 来源


def 事件审批(状态):
    '审批在等、允许、拒绝、取消或不可用'
    if 状态=='asked':
        return '等待审批'
    if 状态=='allowed-once':
        return '允许一次'
    if 状态=='rejected':
        return '拒绝'
    if 状态=='cancelled':
        return '取消'
    if 状态=='unavailable':
        return '不可用'
    return '' if 状态 is None else 状态


def 事件说明(事件):
    '一行能读完的说明'
    种类=事件.get('kind')
    if 种类=='request-header':
        文=事件原因(事件.get('reason'))+' · '+str(事件.get('toolCount') or 0)+' 个工具'
        if 事件.get('series') is True:
            return 文+' · '+'新序列'
        return 文
    if 种类=='system-prompt':
        return 事件动作(事件.get('surfaceOp'))+' · '+格式字符(事件.get('chars'))+' 字符'
    if 种类=='tool-set':
        段=[]
        if len(事件.get('added') or [])>0:
            段.append('新增 '+', '.join(事件['added']))
        if len(事件.get('removed') or [])>0:
            段.append('移除 '+', '.join(事件['removed']))
        return ' · '.join(段)
    if 种类=='context-prune':
        return '裁剪 '+格式词数(事件.get('shadowedTokens'))+' tokens'
    if 种类=='request-context':
        return str(事件.get('provider') or '')+' / '+str(事件.get('model') or '')+' · 提示词模式 '+str(事件.get('status') or '')
    if 种类=='model-retry':
        return '第 '+str(事件.get('retry') or 0)+' 次重试 · 等待 '+格式毫秒(事件.get('delayMs'))
    if 种类=='model-attempt':
        return '未提交消息的模型尝试'
    if 种类=='context-refresh':
        return 事件来源(事件.get('status'))+' · '+格式字符(事件.get('chars'))+' 字符'
    if 种类=='approval':
        return str(事件.get('label') or '')+' · '+事件审批(事件.get('status'))
    return ''


def 放事件行(事件):
    '一条非步骤事件。不进步骤合计'
    #有错误就续进标题；侧栏按种类取动作、来源或审批状态
    标题='非步骤事件行：解释请求、提示词、工具集、重试、上下文刷新、审批和裁剪变化，不计入轮次的步骤合计'
    if 事件.get('error') is not None:
        标题=标题+'\n'+str(事件['error'])
    种类=事件.get('kind')
    if 事件.get('provider') is not None and 事件.get('model') is not None:
        侧=str(事件['provider'])+' / '+str(事件['model'])
    elif 种类=='system-prompt':
        侧=事件动作(事件.get('surfaceOp'))
    elif 种类=='tool-set':
        侧='工具集变更'
    elif 种类=='context-refresh':
        侧=事件来源(事件.get('status'))
    elif 种类=='approval':
        侧=事件审批(事件.get('status'))
    else:
        侧=''
    #数值列留空，时间格用破折号，这一行不进步骤合计
    空度量={'context':None,'output':None,'cacheHit':None,'ttft':None,'model':None,'tps':None,'tool':None,'cacheRead':None,'cacheWrite':None}
    return tr(
        {'data-dsh-css':样式模块,'class':'eventRow','title':标题},
        td(
            {'data-dsh-css':样式模块,'class':'stepCell'},
            span(
                {'data-dsh-css':样式模块,'class':'rowTagWhen'},
                span({'data-dsh-css':样式模块,'class':'compactionTag'},事件名(事件.get('kind'))),
                步骤钟(格式时钟(事件.get('time'))),
            ),
        ),
        td(
            {'data-dsh-css':样式模块,'class':'promptCell'},
            span({'data-dsh-css':样式模块,'class':'stepWhen'},侧),
        ),
        td({'data-dsh-css':样式模块,'class':'stepDid'},事件说明(事件)),
        放上下文(None,'stepMetric',None),
        *放数值(度量格(空度量),'stepMetric'),
        td({'data-dsh-css':样式模块,'class':'stepMetric','title':'非步骤事件行：解释请求、提示词、工具集、重试、上下文刷新、审批和裁剪变化，不计入轮次的步骤合计'},破折号),
    )


def 放压缩行(压缩,现在,刻度):
    '压缩单独一行，不并进步骤合计'
    #起止都有才画成区间；模型和供应商缺一时仍写压缩中
    范围钟=格式时钟(压缩.get('startTime'))
    if 压缩.get('endTime') is not None:
        范围钟=范围钟+'–'+格式时钟(压缩['endTime'])
    if 压缩.get('provider') is not None and 压缩.get('model') is not None:
        模型=str(压缩['provider'])+' / '+str(压缩['model'])
    else:
        模型='压缩中…'
    #有遮蔽词数或摘要长度才写说明，否则这一段仍是压缩中
    段=[]
    if 压缩.get('shadowedTokens') is not None:
        段.append('压缩 '+格式词数(压缩['shadowedTokens'])+' tokens 历史')
    if 压缩.get('summaryChars') is not None:
        段.append('摘要 '+格式字符(压缩['summaryChars'])+' 字符')
    if len(段)==0:
        段.append('压缩中…')
    #用量只留上下文、输出和缓存；时间条按这次压缩的墙钟
    度量={
        'context':压缩.get('context'),'output':压缩.get('output'),'cacheHit':压缩.get('cacheHit'),
        'ttft':None,'model':None,'tps':None,'tool':None,
        'cacheRead':压缩.get('cacheRead'),'cacheWrite':压缩.get('cacheWrite'),
    }
    return tr(
        {'data-dsh-css':样式模块,'class':'compactionRow','title':'压缩调用单独展示，不并入轮次的步骤合计'},
        td(
            {'data-dsh-css':样式模块,'class':'stepCell'},
            span(
                {'data-dsh-css':样式模块,'class':'rowTagWhen'},
                span({'data-dsh-css':样式模块,'class':'compactionTag'},'压缩'),
                步骤钟(范围钟),
            ),
        ),
        td({'data-dsh-css':样式模块,'class':'promptCell stepWhen','title':模型},模型),
        td({'data-dsh-css':样式模块,'class':'stepDid'},' · '.join(段)),
        放上下文(压缩.get('context'),'stepMetric',None),
        *放数值(度量格(度量),'stepMetric'),
        放时间({
            'running':压缩.get('running') is True,
            'startTime':压缩.get('startTime'),
            'wall':压缩.get('wall'),
            'ttft':None,'model':None,'tool':None,'toolWall':None,
        },max(刻度,压缩.get('wall') or 0),None,'stepMetric','barStep',现在),
    )


def 放更多(回合,状态,改状态):
    '步数太多时的筛选和展开全部'
    #不超过上限且没有筛选时，不另起一行
    总数=len(回合.get('steps') or [])
    筛选=状态.get('filter')
    if 总数<=步上限 and 筛选 is None:
        return None
    #每个工具一颗筛子，点中的只留用到它的步
    切片=步骤切片(回合,状态)
    子=[span({'data-dsh-css':样式模块,'class':'moreText'},'共 '+str(总数)+' 步')]
    for 条目 in 回合.get('tools') or []:
        开=筛选==条目.get('name')

        def 点击_筛选项(事件=None,名=条目.get('name'),开=开):
            '点一颗筛子只看这个工具'
            拦住(事件)
            改状态({'filter':None if 开 else 名})

        子.append(button(
            {
                'data-dsh-css':样式模块,
                'class':'chipOn' if 开 else 'chip',
                'type':'button',
                'title':'只看 '+str(条目.get('name') or ''),
                'aria-pressed':'true' if 开 else 'false',
                '被点击时':点击_筛选项,
            },
            span({'data-dsh-css':样式模块,'class':'dot '+色调类名(条目.get('name'))}),
            str(条目.get('name'))+' ×'+str(条目.get('count')),
        ))
    #已经筛过就写命中步数，并给取消
    if 筛选 is not None:
        子.append(span(
            {'data-dsh-css':样式模块,'class':'moreText'},
            str(len(切片['pool']))+' 步用到 '+str(筛选),
        ))

        def 点击_清空按钮(事件=None):
            '清掉工具筛选'
            拦住(事件)
            改状态({'filter':None})

        子.append(button(
            {'data-dsh-css':样式模块,'class':'button','type':'button','被点击时':点击_清空按钮},
            '取消筛选',
        ))
    #正在看全部时改回最新若干步，否则给出显示全部
    if 状态.get('mode')=='all' and len(切片['pool'])>步上限:
        def 点击_尾部按钮(事件=None):
            '只看最新若干步'
            拦住(事件)
            改状态({'mode':'tail'})

        子.append(button(
            {'data-dsh-css':样式模块,'class':'button','type':'button','被点击时':点击_尾部按钮},
            '只看最新 '+str(步上限)+' 步',
        ))
    elif len(切片['shown'])<len(切片['pool']):
        def 点击_全部按钮(事件=None):
            '展开这一轮的全部步骤'
            拦住(事件)
            改状态({'mode':'all'})

        子.append(button(
            {'data-dsh-css':样式模块,'class':'button','type':'button','被点击时':点击_全部按钮},
            '显示全部 '+str(len(切片['pool']))+' 步',
        ))
    return tr(
        {'data-dsh-css':样式模块},
        td({'data-dsh-css':样式模块,'class':'moreCell','colspan':总列数},*子),
    )


def 放步骤(回合,现在,状态,显示事件,显示增量,切详情,改状态,交互,回答根表):
    '展开后的步骤、夹在中间的压缩和事件。返回行，交给表体一次建成'
    #先算步间隔、上下文增量和这一列的时间刻度
    间隔=步间隔(回合)
    增量=上下文增量(回合) if 显示增量 else None
    打开=状态.get('open') or {}
    步刻度=0
    for 步骤 in 回合.get('steps') or []:
        跨=总跨度(步骤,现在)
        if 跨 is not None and 跨>步刻度:
            步刻度=跨
    显示=步骤切片(回合,状态)['shown']
    压缩列=list(回合.get('compactions') or []) if 显示事件 else []
    事件列=list(回合.get('events') or []) if 显示事件 else []
    压标=0
    事标=0
    行列表=[]

    def 放到(时刻):
        '时刻之前的压缩和事件先画出来。时刻为空表示收尾'
        nonlocal 压标,事标
        界限=float('inf') if 时刻 is None else 时刻
        while 压标<len(压缩列):
            条目=压缩列[压标]
            if not 是数(条目.get('startTime')) or 条目['startTime']>界限:
                break
            行列表.append(放压缩行(条目,现在,步刻度))
            压标=压标+1
        while 事标<len(事件列):
            条目=事件列[事标]
            if not 是数(条目.get('time')) or 条目['time']>界限:
                break
            行列表.append(放事件行(条目))
            事标=事标+1

    #每一步前面先排时刻更早的压缩和事件
    for 步骤 in 显示:
        放到(步骤.get('startTime') if 是数(步骤.get('startTime')) else None)
        有回答=步骤.get('answerBody') is not None
        有详情=len(步骤.get('calls') or [])>0 or 有回答
        类名=''
        if 有详情:
            类名='stepRowClickable'
        if (步骤.get('toolErrors') or 0)>0:
            类名=(类名+' ' if 类名 else '')+'stepRowError'
        展开=打开.get(步骤.get('step')) is True
        范围子=[]
        if 有详情:
            def 点击_步骤钮(事件=None,步号=步骤.get('step')):
                '点第几步的按钮只切这一步'
                拦住(事件)
                切详情(步号)

            范围子.append(button(
                {
                    'data-dsh-css':样式模块,
                    'class':'rowToggle',
                    'type':'button',
                    'aria-expanded':'true' if 展开 else 'false',
                    'aria-label':'展开或折叠第 '+str(步骤.get('step'))+' 步的工具详情',
                    'title':'点这一行展开或收起工具详情',
                    '被点击时':点击_步骤钮,
                },
                '第 '+str(步骤.get('step'))+' 步',
            ))
        else:
            范围子.append('第 '+str(步骤.get('step'))+' 步')
        范围子.extend(放状态(步骤))
        if not 是数(步骤.get('startTime')):
            范围子.append(span(
                {'data-dsh-css':样式模块,'class':'partialHint','title':'这一步的开始与结束事件不在当前事件窗口里（页签重连或窗口重建时被截断），首 token、模型用时、总用时都没有起点可以相减；重新加载页签会从完整窗口重新装配'},
                ' · '+'起止未知',
            ))
        if 有详情:
            范围子.append(span(
                {'data-dsh-css':样式模块,'class':'detailHint'},
                ' · '+('收起' if 展开 else '详情'),
            ))
        触发属性={'data-dsh-css':样式模块,'class':'promptCell'}
        触发子=[]
        可见间隔=间隔.get(步骤.get('step'))
        if 可见间隔 is None or 可见间隔<步间隔下限:
            可见间隔=None
        if 是数(步骤.get('startTime')):
            提示=['步骤开始于 '+格式日期毫秒(步骤['startTime'])]
            if 可见间隔 is not None:
                提示.append('距上一步 '+格式毫秒(可见间隔))
            触发属性['title']='\n'.join(提示)
            何时子=[步骤钟(格式步时钟(步骤['startTime']))]
            if 可见间隔 is not None:
                何时子.append(span(
                    {'data-dsh-css':样式模块,'class':'stepGap'},
                    '距上一步 '+格式毫秒(可见间隔),
                ))
            触发子.append(span({'data-dsh-css':样式模块,'class':'stepWhen'},*何时子))
        行属性={'data-dsh-css':样式模块}
        if 类名!='':
            行属性['class']=类名
        if 有详情:
            def 点击_行(事件=None,步号=步骤.get('step')):
                '点这一行展开或收起工具详情'
                切详情(步号)

            行属性['title']='点这一行展开或收起工具详情'
            行属性['被点击时']=点击_行
        行列表.append(tr(
            行属性,
            td({'data-dsh-css':样式模块,'class':'stepCell'},*范围子),
            td(触发属性,*触发子),
            放步执行(步骤),
            放上下文(步骤.get('context'),'stepMetric',None if 增量 is None else 增量.get(步骤.get('step'))),
            *放数值(度量格(步骤),'stepMetric'),
            放时间(步骤,步刻度,间隔.get(步骤.get('step')),'stepMetric','barStep',现在),
        ))
        if 展开:
            键=f'{回合.get("turn")}:{步骤.get("step")}'
            行列表.append(放详情(步骤,状态,改状态,交互,回答根表.get(键)))
    放到(None)
    return 行列表


def 放轮次(回合,展开,状态,现在,轮刻度,口径,显示事件,显示增量,增量,切详情,改状态,交互,回答根表):
    '一轮的头。展开后连同步骤行与更多行一起返回'
    #整行和按钮都切这一轮的展开，开始时刻跟在轮次后面
    切换=交互['切换']

    def 点击_行(事件=None):
        '整行负责展开或折叠这一轮'
        切换(事件)

    范围子=[button(
        {
            'data-dsh-css':样式模块,
            'class':'rowToggle',
            'type':'button',
            'aria-expanded':'true' if 展开 else 'false',
            'aria-label':'展开或折叠第 '+str(回合.get('turn'))+' 轮',
            'title':'展开或折叠这一轮的每一步',
            '被点击时':点击_行,
        },
        '第 '+str(回合.get('turn'))+' 轮',
    )]
    if 是数(回合.get('startTime')):
        范围子.append(span(
            {
                'data-dsh-css':样式模块,
                'class':'turnClock',
                'title':'这一轮开始于 '+格式日期(回合['startTime']),
            },
            ' · '+格式短日期(回合['startTime']),
        ))
    范围子.extend(放状态(回合))
    行=tr(
        {
            'data-dsh-css':样式模块,
            'class':'turnRow',
            'data-turn':str(回合.get('turn')),
            'title':'展开或折叠这一轮的每一步',
            '被点击时':点击_行,
        },
        td({'data-dsh-css':样式模块,'class':'turnCell'},*范围子),
        放触发(回合,交互),
        放轮执行(回合),
        放上下文(回合上下文(回合,口径),'turnMetric',增量),
        *放数值(度量格(回合),'turnMetric'),
        放时间(回合,轮刻度,None,'turnMetric','barTurn',现在),
    )
    #折叠时只交回头行；展开后再接筛选行和步骤行
    行列表=[行]
    if not 展开:
        return 行列表
    更多=放更多(回合,状态,改状态)
    if 更多 != None:
        行列表.append(更多)
    行列表.extend(放步骤(
        回合,现在,状态,显示事件,显示增量,切详情,改状态,交互,回答根表,
    ))
    return 行列表


def 放合计(合计,全量,现在):
    '页脚合计。全量来自宿主投影，否则是本窗口'
    #标题按全量或本窗口切换，时间条用合计墙钟且不含跨轮空隙
    return tr(
        {'data-dsh-css':样式模块,'class':'totalsRow','title':'整段会话合计；总用时为模型用时 + 工具用时（不含跨轮空隙）' if 全量 else '当前已加载窗口的合计；上下文为各步累计值'},
        td(
            {'data-dsh-css':样式模块,'class':'totalsLabel','colspan':2},
            span({'data-dsh-css':样式模块,'class':'totalsTitle'},'全量合计' if 全量 else '本窗口合计'),
            span(
                {'data-dsh-css':样式模块,'class':'totalsMeta'},
                ' · '+str(合计.turnCount)+' 轮 · '+str(合计.stepCount)+' 步',
            ),
        ),
        td({'data-dsh-css':样式模块,'class':'turnMetric'}),
        放上下文(合计.context,'turnMetric',None),
        *放数值(度量格(合计字典(合计)),'turnMetric'),
        放时间({
            'running':False,'startTime':None,'wall':合计.wall,
            'ttft':合计.ttft,'model':合计.model,'tool':合计.tool,'toolWall':合计.toolWall,
        },合计.wall or 0,None,'turnMetric','barTurn',现在),
    )
