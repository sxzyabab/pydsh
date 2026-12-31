'一张变更请求。别的界面也可以复用'
from __future__ import annotations
lazy from pywebbridge.元素 import a,article,button,div,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..骨架.字形 import 变更请求字形
lazy from ..会话与工作树.状态 import 推导色调,色调文案,生成检查摘要,选取旗标
lazy from .变更地址 import 生成变更地址,读取编号
lazy from ..样式_代码托管页 import 所有样式,样式模块

__all__=['变更请求卡片']

评审键表=frozendict({
    'approved':'approved',
    'changes-requested':'changesRequested',
    'review-required':'required',
    'none':'none',
})


class 说明行(div):
    '检查、评审、合并的一行'
    def __init__(自身,标签文:str,行值:str):
        '标签在前，值在后'
        super().__init__({'data-dsh-css':样式模块,'class':'row'},
            span({'data-dsh-css':样式模块,'class':'rowLabel'},标签文),
            span({'data-dsh-css':样式模块,'class':'rowValue'},行值))


def 检查句(种类:str,次数:int)->str:
    '检查结果一行字'
    if 种类=='running':
        return '检查中'
    if 种类=='passed':
        return '检查通过'
    if 种类=='failed':
        return str(次数)+' 项检查失败'
    if 种类=='cancelled':
        return '已取消 '+str(次数)+' 项检查'
    if 种类=='failedUnlisted':
        return '检查失败'
    return '没有检查'


def 评审句(代码:str)->str:
    '评审结果一行字'
    if 代码=='approved':
        return '已批准'
    if 代码=='changesRequested':
        return '要求修改'
    if 代码=='required':
        return '等待评审'
    return '尚未请求评审'


def 合并句(代码:str,基线:str)->str:
    '合并结果一行字'
    if 代码=='mergeable':
        return '无冲突'
    if 代码=='conflicting':
        return '与 '+str(基线)+' 有冲突'
    return '正在检查冲突'


def 显示名文(条目:dict,快照:dict|None,编号:int|None)->str:
    '编号优先。没有快照标题就退回地址'
    if 编号 is not None:
        return '#'+str(编号)
    if 快照 is not None and 快照.get('title'):
        return 快照.get('title')
    return 条目.get('url') or ''


class 变更请求卡片(组件):
    '状态、标题、编号，以及展开后的检查、评审、合并和变更'
    __样式表__=所有样式
    需要页面能力=True#点标题要在浏览器里打开

    def 取条目(自身)->dict:
        '这一轮的条目'
        return 自身.属性.get('entry') or {}

    def 取快照(自身)->dict|None:
        '条目里的快照，没有就是 None'
        条目=自身.取条目()
        快照=条目.get('snapshot')
        return 快照 if isinstance(快照,dict) else None

    def 取展开(自身)->bool:
        '展开状态由份额决定'
        return 自身.属性.get('expanded') is True

    def 点击_打开按钮(自身,事件:object|None=None):
        '拦住跳转。标题不再可点开外链'
        事件.preventDefault()

    def 点击_切换按钮(自身,事件:object|None=None):
        '展开或收起，并记住用户的选择'
        回调=自身.属性.get('onToggle')
        if callable(回调):
            回调(not 自身.取展开())

    def 点击_变更按钮(自身,事件:object|None=None):
        '打开变更视图'
        回调=自身.属性.get('openChanges')
        if not callable(回调):
            return
        条目=自身.取条目()
        回调(生成变更地址({
            'sessionId':自身.属性.get('sessionId'),
            'source':{'kind':'change','url':条目.get('url')},
        }))

    def 点击_准备按钮(自身,事件:object|None=None):
        '草稿标成可评审'
        回调=自身.属性.get('markReady')
        if callable(回调):
            回调(自身.取条目())

    def 点击_合并按钮(自身,事件:object|None=None):
        '用快照里的第一种合并方式'
        回调=自身.属性.get('merge')
        if not callable(回调):
            return
        条目=自身.取条目()
        快照=自身.取快照() or {}
        方式=(快照.get('mergeMethods') or ['merge'])[0]
        回调(条目,{'method':方式,'headSha':快照.get('headSha')})

    def 状态文(自身)->str:
        '收缩时状态行带上检查、评审与冲突摘要'
        快照=自身.取快照()
        色调名=推导色调(快照)
        文=色调文案(色调名)
        if 快照 is None or 自身.取展开():
            return 文
        摘要=生成检查摘要(快照)
        if 摘要['kind']!='none':
            文=文+' · '+检查句(摘要['kind'],摘要.get('count',0))
        注意旗=选取旗标(快照)
        if 注意旗=='changesRequested':
            文=文+' · 要求修改'
        elif 注意旗=='conflicting':
            文=文+' · 有冲突'
        elif 注意旗=='draft':
            文=文+' · 草稿'
        return 文

    def 行描述(自身,快照:dict)->object:
        '三行说明和一行变更入口'
        检查摘要=生成检查摘要(快照)
        值表=(
            ('检查',检查句(检查摘要['kind'],检查摘要.get('count',0))),
            ('评审',评审句(评审键表.get(快照.get('reviewDecision'),'none'))),
            ('合并',合并句(str(快照.get('mergeability') or 'unknown'),快照.get('baseBranch') or '')),
        )
        子=[]
        for 标签文,行值 in 值表:
            子.append(说明行(标签文,行值))
        子.append(button({
            'data-dsh-css':样式模块,'class':'row','type':'button',
            '被点击时':自身.点击_变更按钮,
        },'变更'))
        return div({'data-dsh-css':样式模块,'class':'rows'},*子)

    def 渲染(自身)->object:
        '状态字形在前，标题常驻。展开时接行区与页脚'
        #编号、标题和色调都从这一轮条目取
        条目=自身.取条目()
        快照=自身.取快照()
        色调名=推导色调(快照)
        编号=读取编号(条目)
        显示名=显示名文(条目,快照,编号)
        标题文=快照.get('title') if 快照 is not None and 快照.get('title') else 显示名
        展开=自身.取展开()
        标题属性={'data-dsh-css':样式模块,'class':'changeTitle','被点击时':自身.点击_打开按钮}
        网址=条目.get('url') or ''
        if 网址:
            标题属性['href']=网址
        标题区=div(
            {'data-dsh-css':样式模块,'class':'headText'},
            a(标题属性,标题文),
            div({'data-dsh-css':样式模块,'class':'meta'},自身.状态文()),
        )
        头子=[
            变更请求字形(tone=色调名,label='变更请求状态：'+色调文案(色调名)),
            标题区,
            按钮(('收起 ' if 展开 else '展开 ')+str(显示名),
                变体='ghost',尺寸='sm',按下=自身.点击_切换按钮),
        ]
        子=[div({'data-dsh-css':样式模块,'class':'changeHead'},*头子)]
        表={'data-dsh-css':样式模块,'class':'change'}
        if 展开:
            表['data-expanded']=''

        #没收开或没有快照就只留头部
        if not 展开 or 快照 is None:
            return article(表,*子)

        #展开后接三行说明，草稿和可合并才出页脚
        子.append(自身.行描述(快照))
        脚子=[]
        if 快照.get('draft') and callable(自身.属性.get('markReady')):
            脚子.append(按钮('标记为可评审',变体='ghost',尺寸='sm',按下=自身.点击_准备按钮))
        if 快照.get('mergeableNow') is True and callable(自身.属性.get('merge')):
            脚子.append(按钮('合并',变体='primary',尺寸='sm',按下=自身.点击_合并按钮))
        if len(脚子)>0:
            子.append(div({'data-dsh-css':样式模块,'class':'footer'},*脚子))
        return article(表,*子)
