'统计表的共用单元格：表头、数值、时间条、状态与配色'
from pywebbridge.元素 import col,colgroup,div,span,td,th,thead,tr
from .格式 import 破折号,条份额,格式百分,格式毫秒,格式短词数,格式速度,格式词数,格式词数增量,格式时钟
from .用量 import 是数
from .样式_统计 import 样式模块

__all__=[
    '列名','总列数','工具色调','色调类','列读取','列格式',
    '数量小字','空块','块元','步骤钟','表头格',
    '时间在跑','总跨度','色调下标','色调类名','拦住',
    '填表头','数字格','度量格','放数值','放上下文','放时间','放状态',
]

列名=('context','output','cache','ttft','model','tps','tool')
总列数=len(列名)+4
工具色调={
    'read':0,'glob':1,'grep':1,'edit':2,'write':2,'apply_patch':2,
    'pwsh':4,'shell':4,'bash':4,'web_fetch':5,'web_search':5,
    'ask_user_question':3,'todo_write':7,'subagent':5,'subagent_fork':5,
}
色调类=('tone0','tone1','tone2','tone3','tone4','tone5','tone6','tone7')

def 读上下文(度量):
    '度量里的上下文词数'
    return 度量.get('context')

def 读输出(度量):
    '度量里的输出词数'
    return 度量.get('output')

def 读缓存命中(度量):
    '度量里的缓存命中率'
    return 度量.get('cacheHit')

def 读首字延迟(度量):
    '度量里的首 token 延迟'
    return 度量.get('ttft')

def 读模型用时(度量):
    '度量里的模型用时'
    return 度量.get('model')

def 读输出速度(度量):
    '度量里的输出速度'
    return 度量.get('tps')

def 读工具用时(度量):
    '度量里的工具用时'
    return 度量.get('tool')

列读取={
    'context':读上下文,
    'output':读输出,
    'cache':读缓存命中,
    'ttft':读首字延迟,
    'model':读模型用时,
    'tps':读输出速度,
    'tool':读工具用时,
}
列格式={
    'context':格式短词数,'output':格式短词数,'cache':格式百分,
    'ttft':格式毫秒,'model':格式毫秒,'tps':格式速度,'tool':格式毫秒,
}


class 数量小字(span):
    '工具量后面的一档小字'
    def __init__(自身,*子节点):
        '行数、改动或字符'
        super().__init__({'data-dsh-css':样式模块,'class':'didStat'},*子节点)


class 空块(div):
    '详情里的一条空态说明'
    def __init__(自身,文本):
        '只有文字不同'
        super().__init__({'data-dsh-css':样式模块,'class':'blockEmpty'},文本)


class 块元(span):
    '调用块或详情头上的一项元数据'
    def __init__(自身,文本):
        '文字由调用方拼好'
        super().__init__({'data-dsh-css':样式模块,'class':'blockMeta'},文本)


class 步骤钟(span):
    '步骤开始时刻'
    def __init__(自身,文本):
        '文字已格式化'
        super().__init__({'data-dsh-css':样式模块,'class':'stepClock'},文本)


class 表头格(th):
    '一格表头。提示写在 title 上'
    def __init__(自身,类名,提示,文字):
        '类名只有 thLeft 与 th 两种'
        super().__init__({'data-dsh-css':样式模块,'class':类名,'title':提示},文字)


def 时间在跑(度量):
    '还在跑，而且墙钟还没量到'
    return 度量.get('running') is True and not 是数(度量.get('wall')) and 是数(度量.get('startTime'))


def 总跨度(度量,现在):
    '已量到的墙钟。还在跑就用到现在的已用时间'
    if 是数(度量.get('wall')):
        return 度量['wall']
    if 是数(度量.get('startTime')) and 度量.get('running') is True:
        return max(0,现在-度量['startTime'])
    return None


def 色调下标(名称):
    '固定工具用固定色。其余名字哈希到色板'
    if 名称 is None:
        return 7
    if 名称 in 工具色调:
        return 工具色调[名称]
    哈希=0
    for 字 in 名称:
        哈希=(哈希*31+ord(字))%9973
    return 哈希%len(色调类)


def 色调类名(名称):
    '这个工具名的色调类'
    return 色调类[色调下标(名称)]


def 拦住(事件):
    '不让点击冒到会切换展开的行上'
    if 事件 != None and hasattr(事件,'stopPropagation'):
        事件.stopPropagation()


def 填表头():
    '范围、触发、执行和七个度量列。返回列组和表头，交给表格一次建成'
    #先按总列数铺空列，宽度交给样式
    列描述=[]
    序=0
    while 序<总列数:
        列描述.append(col({}))
        序=序+1
    列标题={
        'context':('上下文','该步 usage 的输入词数 + 缓存读 + 缓存写'),
        'output':('输出','该步 usage 的输出词数'),
        'cache':('缓存命中','缓存读 ÷（输入 + 缓存读 + 缓存写）：提示词里命中缓存的比例'),
        'ttft':('首 token','步开始到第一个输出片段（TTFT）'),
        'model':('模型用时','步开始到收到完整回复（含首 token 延迟）'),
        'tps':('输出速度','输出词数 ÷ 生成秒数（TPS，tok/s）'),
        'tool':('工具用时','该步内每次工具调用到拿到结果的耗时之和；还没有结果的调用不计'),
    }
    #轮次、触发、执行三列的提示写在 title 上
    头格=[
        表头格('thLeft','轮次行是该轮的合计；点一行展开或折叠它的每一步','轮次 / 步骤'),
        表头格('thLeft','这一轮是由什么触发的；人写的提示词显示正文，自动触发显示来源标签','触发'),
        表头格('thLeft','该步调用的工具与次数；没有工具调用的步显示回答正文的摘要','执行内容'),
    ]
    #度量列按列名取标题，最后一列是总用时
    for 名 in 列名:
        字,提示=列标题[名]
        头格.append(表头格('th',提示,字))
    头格.append(表头格(
        'th',
        '总用时拆分：浅蓝 首 token、蓝 生成、橙 工具调用、灰 其余。条长按平方根刻度，步只和同一轮的步比，轮只和轮比',
        '总用时',
    ))
    return (
        colgroup({'data-dsh-css':样式模块},*列描述),
        thead(
            {'data-dsh-css':样式模块},
            tr({'data-dsh-css':样式模块},*头格),
        ),
    )


def 数字格(数值,格式,未完):
    '一个数和它的提示。还没完的标成下限'
    if not 是数(数值):
        return {'text':破折号,'title':'未记录'}
    文=格式(数值)
    if 未完 is None or 未完<=0:
        return {'text':文,'title':''}
    return {'text':'≥ '+文,'title':f'还有 {未完} 次工具调用没有拿到结果，这里是已知耗时的下限'}


def 度量格(度量):
    '一行的数值列，顺序与表头一致'
    #未完成的首 token、模型、工具耗时标成下限
    列=[]
    for 名 in 列名:
        未完=None
        if 名=='ttft':
            未完=度量.get('ttftPending')
        elif 名=='model':
            未完=度量.get('modelPending')
        elif 名=='tool':
            未完=度量.get('toolPending')
        格=数字格(列读取[名](度量),列格式[名],未完)
        #缓存命中有读写真值时，标题改成分项词数
        if 名=='cache' and 是数(度量.get('cacheHit')):
            if 是数(度量.get('cacheRead')) or 是数(度量.get('cacheWrite')):
                读=度量.get('cacheRead') or 0
                写=度量.get('cacheWrite') or 0
                if 是数(度量.get('cacheContext')):
                    上下文=度量['cacheContext']
                elif 是数(度量.get('context')):
                    上下文=度量['context']
                else:
                    上下文=读+写
                输入=max(0,上下文-读-写)
                格['title']=f'缓存读 {格式词数(读)} · 输入 {格式词数(输入)} · 缓存写 {格式词数(写)}'
            else:
                格['title']='缓存读 ÷（输入 + 缓存读 + 缓存写）：提示词里命中缓存的比例'
        格['name']=名
        列.append(格)
    return 列


def 放数值(格列,类名):
    '上下文之后的数值格'
    列=[]
    for 格 in 格列[1:]:
        属性={'data-dsh-css':样式模块,'class':类名}
        if 格.get('title'):
            属性['title']=格['title']
        列.append(td(属性,格['text']))
    return 列


def 放上下文(数值,类名,增量):
    '上下文和相对上一测点的增量'
    子=[span({'data-dsh-css':样式模块,'class':'num'},格式短词数(数值))]
    if 是数(增量) and 增量!=0:
        差类='numDelta deltaUp' if 增量>0 else 'numDelta deltaDown'
        子.append(span({'data-dsh-css':样式模块,'class':差类},格式词数增量(增量)))
    return td({'data-dsh-css':样式模块,'class':类名},*子)


def 放时间(度量,刻度,间隔,类名,轨类,现在):
    '四段时间条和总用时'
    #没有总用时就只画破折号
    总=总跨度(度量,现在)
    if 总 is None or 总<=0:
        return td(
            {'data-dsh-css':样式模块,'class':类名,'title':'未记录'},
            span({'data-dsh-css':样式模块,'class':'timeValue'},破折号),
        )
    #把首词、解码、工具和其余切成四段
    在跑=时间在跑(度量)
    首词=min(度量['ttft'],总) if 是数(度量.get('ttft')) else 0
    模型=min(度量['model'],总) if 是数(度量.get('model')) else 首词
    工具跨=度量.get('toolWall') if 是数(度量.get('toolWall')) else 度量.get('tool')
    工具=min(工具跨,总) if 是数(工具跨) else 0
    解码=max(0,模型-首词)
    其余=max(0,总-模型-工具)
    份额=条份额(总,刻度)
    段=[]
    if 首词>0:
        段.append(('barSegment barTtft',首词))
    if 解码>0:
        段.append(('barSegment barDecode',解码))
    if 工具>0:
        段.append(('barSegment barTool',工具))
    if 其余>0:
        段.append(('barSegment barRest',其余))
    部分=[
        f'首 token {格式毫秒(首词)}',
        f'生成 {格式毫秒(解码)}',
        f'工具调用 {格式毫秒(工具)}',
        f'其余 {格式毫秒(其余)}',
        f'总用时 {格式毫秒(总)}',
    ]
    if 是数(度量.get('startTime')):
        部分.insert(0,f'开始于 {格式时钟(度量["startTime"])}')
    if 间隔 is not None and 间隔>0:
        部分.append(f'距上一步 {格式毫秒(间隔)}')
    if 在跑:
        部分.append('还没结束，这是已用时间')
    段节点=[]
    for 类,长 in 段:
        段节点.append(span(
            {'data-dsh-css':样式模块,'class':类},
            样式={'弹性增长':str(长)},
        ))
    return td(
        {'data-dsh-css':样式模块,'class':类名,'title':' · '.join(部分)},
        div(
            {'data-dsh-css':样式模块,'class':'timeWrap'},
            div(
                {'data-dsh-css':样式模块,'class':轨类},
                div(
                    {'data-dsh-css':样式模块,'class':'barFill'},
                    *段节点,
                    样式={'宽度':str(round(份额*100))+'%'},
                ),
            ),
            span(
                {'data-dsh-css':样式模块,'class':'timeRunning' if 在跑 else 'timeValue'},
                ('≥ ' if 在跑 else '')+格式毫秒(总),
            ),
        ),
    )


def 放状态(度量):
    '进行中、中断、未完成、重试和缓存未命中'
    列=[]
    if 度量.get('running') is True:
        列.append(span(
            {'data-dsh-css':样式模块,'class':'stateRunning'},
            '进行中',
        ))
    elif 度量.get('interrupted') is True:
        列.append(span(
            {'data-dsh-css':样式模块,'class':'stateWarn'},
            '中断',
        ))
    elif 度量.get('aborted') is True:
        列.append(span(
            {'data-dsh-css':样式模块,'class':'stateMuted','title':'该步已经结束，但没有收到完整回复（多为被取消或失败）'},
            '未完成',
        ))
    if (度量.get('retries') or 0)>0:
        列.append(span(
            {'data-dsh-css':样式模块,'class':'stateWarn'},
            f'重试 {度量.get("retries")} 次',
        ))
    if 是数(度量.get('cacheHit')) and 度量['cacheHit']<0.5:
        列.append(span(
            {'data-dsh-css':样式模块,'class':'stateWarn','title':'这一步的提示词几乎没命中缓存：进程重启、会话恢复后的第一次请求都是这样，输入按全价计'},
            '缓存未命中',
        ))
    return 列
