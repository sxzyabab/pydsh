'一家识别提供方的准备卡片：估算、步骤、下载源与动作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from pywebbridge.元素 import (
    div,
    dl,
    label,
    ol,
    option,
    p,
    section,
    select,
    small,
    strong,
)
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...客户端.ui_基础界面组件 import 按钮
lazy from ...客户端.ui_基础界面组件 import 状态点标记
lazy from ...客户端.ui_基础界面组件 import 描边图标集
lazy from ...工具.线程调度 import 线程调度器#已等待每秒刷新走进程内定时堆
lazy from .音频 import 音频工具
lazy from .样式_语音输入 import 样式模块
lazy from .准备部件 import (
    所有样式,准备文本工具,
    度量小字,度量读数,估算行,下载进度,准备失败,准备披露,步骤行,
)

__all__=['准备卡片','准备卡片工具']


class 准备卡片工具:
    '准备卡片上的步骤色与数字文本'

    @staticmethod
    def 准备语气(准备态:object)->str:
        '步骤点的颜色'
        阶段=准备态.阶段
        if 阶段=='ready' or 阶段=='standby':
            return 'done'
        if 阶段=='failed':
            return 'error'
        if 阶段=='unprepared' or 阶段=='cancelled':
            return 'idle'
        return 'ongoing'

    @staticmethod
    def 量文本(数值:object)->str:
        '整数不带小数点，和字符串化的数字一样'
        数=float(数值)
        if 数==int(数):
            return str(int(数))
        return str(数)


class 准备卡片(组件):
    '一个识别器的资源就绪和准备按钮'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '只存展开、提交与计时状态'
        super().__init__(属性)
        自身.已展开=False
        自身.现在=当前毫秒()#用来算已等待
        自身.错误=''
        自身.下载源=''
        自身.提交中=False#提交中时按钮禁用
        自身.计时=None#每秒刷新已等待

    def 渲染(自身)->object:
        '估算、步骤、下载源和动作'
        #先读阶段和当前步，并按是否准备中同步计时
        提供方=自身.属性.get('provider')
        准备状态=提供方.准备
        阶段=准备状态.阶段
        名称=提供方.名称
        已连接=自身.属性.get('connected') is True
        当前步=None
        for 步骤项 in 准备状态.步骤:
            步态=步骤项.状态
            if 步态=='running' or 步态=='failed' or 步态=='cancelled':
                当前步=步骤项
                break
        准备中=准备卡片工具.准备语气(准备状态)=='ongoing'
        开始于=None
        if 当前步 is not None:
            开始于=当前步.开始毫秒
        if 开始于 is None and isinstance(准备状态,dict) and 'startedAt' in 准备状态:
            开始于=准备状态['startedAt']
        elif (开始于 is None and 准备状态 is not None and
                isinstance(准备状态,dict) is False):
            开始于=getattr(准备状态,'startedAt',None)
        自身.同步计时(准备中,开始于)
        步骤=list(准备状态.步骤)
        来源=自身.来源列表()
        所选=自身.所选源(来源)
        估算=提供方.安装估算
        摘要=自身.算摘要(提供方,准备状态,阶段,名称,已连接,准备中,当前步)
        度量=自身.算度量(准备状态,阶段,准备中,开始于)
        子节点=[strong({},名称)]
        #未准备的本机模型先给出磁盘、内存和耗时估算
        if (阶段=='unprepared' and
                提供方.位置=='host-local' and 估算 is not None):
            子节点.append(div({
                'class':'setupEstimate',
                'data-dsh-css':样式模块,
            },
                p({},'将在运行 DSH 的机器上下载本地模型，无需安装 Python 或编译工具。'),
                dl({},
                    估算行('硬盘空间',准备文本工具.套入(
                        '建议预留约 {gb} GB，包含模型、运行时和下载缓存',
                        {'gb':准备卡片工具.量文本(估算.建议磁盘字节/1000000000)})),
                    估算行('运行内存',准备文本工具.套入(
                        '模型加载后约 {gb} GB，识别时可能更高',
                        {'gb':准备卡片工具.量文本(估算.预期内存字节/1000000000)})),
                    估算行('首次准备',准备文本工具.套入(
                        '参考 {min}–{max} 分钟，取决于网络和机器性能',
                        {
                            'min':准备卡片工具.量文本(估算.最少分钟),
                            'max':准备卡片工具.量文本(估算.最多分钟),
                        })),
                ),
                small({},'以上为估算；网络较慢时可能更久。已下载的资源会复用，默认在闲置后释放模型内存。'),
            ))
        #步骤可展开；收起时把摘要放在标题上
        项列=[]
        for 步骤项 in 步骤:
            项列.append(步骤行(
                步骤项,名称,度量,准备状态,阶段))
        列表=ol({'class':'steps','data-dsh-css':样式模块},*项列)
        收起=[度量读数(度量)]
        if len(步骤)>0:#有步骤才有下箭头
            收起.append(描边图标集.下箭头({}))
        子节点.append(准备披露(
            打开=自身.已展开,
            可展=len(步骤)>0,
            标题='准备步骤' if 自身.已展开 else 摘要,
            图标=状态点标记(
                状态=准备卡片工具.准备语气(准备状态),外观='step',边长=16),
            收起列=收起,
            步骤体=列表,
            切换=自身.切展开,
        ))
        #收起时下载进度和失败说明贴在行下
        if 自身.已展开 is False:
            if (阶段=='downloading' and
                    准备状态.总字节 is not None):
                子节点.append(下载进度(准备状态))
        if 阶段=='failed':
            子节点.append(准备失败(准备状态))
        #可准备且有源时才选下载源
        可准备=阶段 in ('unprepared','cancelled','failed')
        if 可准备 and len(来源)>0:
            选择属性={'aria-label':'模型下载源'}
            if 已连接 is False or 自身.提交中 or len(来源)==1:
                选择属性['disabled']=True
            选择属性['已变更时']=自身.改源
            选项列=[]
            if len(来源)>1:#多个才有自动
                自动属性={'value':''}
                if 所选=='':
                    自动属性['selected']=True
                选项列.append(option(自动属性,'自动选择（推荐）'))
            for 下载源 in 来源:
                if 下载源=='https://huggingface.co':#官方
                    源文='Hugging Face'
                elif 下载源=='https://hf-mirror.com':#镜像
                    源文='HF-Mirror（国内镜像）'
                else:
                    源文=下载源
                源属性={'value':下载源}
                if 下载源==所选:
                    源属性['selected']=True
                选项列.append(option(源属性,源文))
            选择=select(选择属性,*选项列)
            if 所选=='':
                助文='优先使用响应较快的源，下载失败时自动尝试其他源。'
            else:
                助文='仅从所选源下载；已下载并通过校验的文件会复用。'
            子节点.append(div({
                'class':'sourceChoice',
                'data-dsh-css':样式模块,
            },
                label({},'模型下载源',选择),
                度量小字(助文),
            ))
        动作子=[]
        #准备、取消，以及这一次动作自己的失败
        if 可准备:
            动作子.append(按钮(
                子节点='下载并准备' if 阶段=='unprepared' else '重试准备',
                变体='outline',
                尺寸='sm',
                禁用=已连接 is False or 自身.提交中,
                按下=自身.开始准备,
            ))
        if 准备中 and 阶段!='waking':#唤醒中不能取消
            动作子.append(按钮(
                子节点='取消准备',
                变体='ghost',
                尺寸='sm',
                禁用=(已连接 is False or 自身.提交中 or
                    阶段=='cancelling'),
                按下=自身.取消这一次,
            ))
        子节点.append(div({
            'class':'preparationActions',
            'data-dsh-css':样式模块,
        },*动作子))
        if 自身.错误!='':
            子节点.append(p({
                'class':'preparationError',
                'data-dsh-css':样式模块,
                'role':'alert',
            },准备文本工具.套入('语音识别失败：{message}',{'message':自身.错误})))
        return section({
            'class':'preparation',
            'data-dsh-css':样式模块,
            'data-speech-provider':str(提供方.标识),
        },*子节点)

    def 算摘要(自身,提供方:object,准备状态:object,阶段:object,名称:object,已连接:bool,准备中:bool,当前步:object)->str:
        '按阶段给摘要句'
        if 已连接 is False:
            return '正在连接语音服务…'
        if 准备中 and 当前步 is not None:
            return 准备文本工具.步骤句(当前步.种类,名称)
        if 阶段=='downloading':
            return '下载中'
        if 阶段=='failed':
            return '准备失败'
        if 阶段=='ready' and 提供方.位置=='cloud':
            return '云端语音识别已就绪。'
        if 阶段=='unprepared':
            return '首次使用需要下载本地识别模型。'
        if 阶段=='checking':
            return '正在检查本地资源…'
        if 阶段=='loading':
            return 准备文本工具.套入('正在加载 {name}…',{'name':名称})
        if 阶段=='waking':
            return '正在唤醒本地语音…'
        if 阶段=='ready':
            return '本地语音已就绪。'
        if 阶段=='standby':
            return '本地资源已准备，录音时自动唤醒。'
        if 阶段=='cancelled':
            return '准备已取消，已完成的下载会保留。'
        if 阶段=='cancelling':
            return '正在取消准备…'
        return '' if 阶段 is None else str(阶段)

    def 算度量(自身,准备状态:object,阶段:object,准备中:bool,开始于:object)->str:
        '下载字节或已等待秒数'
        if 阶段=='downloading':
            已完成数=准备状态.已完成字节 or 0
            已完成=format(已完成数/1000000,'.1f')
            总计=准备状态.总字节
            if 总计 is None:
                return 准备文本工具.套入('已下载 {completed} MB',{'completed':已完成})
            百分比=str(int(已完成数/总计*100))
            return 准备文本工具.套入('下载：{completed} / {total} MB，{percent}%',{
                'completed':已完成,
                'total':format(总计/1000000,'.1f'),
                'percent':百分比,
            })
        if 准备中 and 开始于 is not None:
            秒=int((自身.现在-开始于)/1000)
            if 秒<0:#时钟回拨
                秒=0
            return 准备文本工具.套入('已等待 {seconds} 秒',{'seconds':秒})
        return ''

    def 切展开(自身,事件:object=None):
        '展开或收起步骤'
        自身.已展开=自身.已展开 is False
        自身.刷新()

    def 改源(自身,事件:object):
        '记下这一次要使用的下载源'
        目标=准备文本工具.读取字段(事件,'target')
        自身.下载源=准备文本工具.读取字段(目标,'value') or ''
        自身.刷新()

    def 执行(自身,动作:可调用):
        '跑一项动作。失败写到错误行，无论成败都结束提交'
        自身.错误=''
        自身.提交中=True
        自身.刷新()
        try:
            动作()
        except Exception as 失败:
            自身.错误=str(失败)
        自身.提交中=False
        自身.刷新()

    def 开始准备(自身):
        '按所选源启动或加入准备'
        提供方=自身.属性.get('provider')
        标识=提供方.标识

        def 动作():
            '空源表示自动选择'
            if 自身.所选源(自身.来源列表())=='':
                自身.属性['prepare'](标识)
            else:
                自身.属性['prepare'](标识,{'downloadSource':自身.所选源(自身.来源列表())})

        自身.执行(动作)

    def 取消这一次(自身):
        '显式取消准备'
        标识=自身.属性.get('provider').标识

        def 动作():
            自身.属性['cancelPreparation'](标识)

        自身.执行(动作)

    def 所选源(自身,来源:list)->str:
        '合法源。只有一个源时用那一个，否则空表示自动'
        if 自身.下载源 in 来源:
            return 自身.下载源
        if len(来源)==1:
            return 来源[0]
        return ''

    def 来源列表(自身)->list:
        '复制成列表，便于判断选中项'
        原始=自身.属性.get('provider').下载源
        return [来源项 for 来源项 in 音频工具.逐项(原始)]

    def 同步计时(自身,准备中:bool,开始于:object):
        '准备过程中每秒刷新已等待'
        需要=准备中 and 开始于 is not None
        if 需要 and 自身.计时 is None:

            def 滴答():
                '更新现在并刷新'
                自身.现在=当前毫秒()
                自身.刷新()

            自身.计时=线程调度器.排间隔(1000,滴答)
        if 需要 is False and 自身.计时 is not None:
            自身.计时()
            自身.计时=None

    def 拆除(自身):
        '停掉计时，再走基类拆除'
        if 自身.计时 is not None:
            自身.计时()
            自身.计时=None
        super().拆除()
