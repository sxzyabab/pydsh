'统计页签：滚动表格、更早历史，以及页脚开关'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from pywebbridge.元素 import button,div,span,table,tbody,tfoot
lazy from ...客户端.ui_基础界面组件 import 图像灯箱
lazy from ...客户端.ui_基础界面组件 import Markdown文本
lazy from ...客户端.ui_基础界面组件 import 分段控件
lazy from ...客户端.ui_基础界面组件 import 开关
lazy from ...客户端.ui_基础界面组件 import 组件
lazy from ...工具.线程调度 import 线程调度器#秒表、图片预览与复制反馈的定时走进程内定时堆
lazy from .合计 import 投影合计
lazy from .快照构建 import 空统计快照,统计变了
lazy from .汇总 import 回合上下文,汇总合计
lazy from .用量 import 是数
lazy from .统计表 import (
    空步视图,图片预览延迟,复制反馈毫秒,建视图状态,默认展开,
    放轮次,放合计,步骤切片,
)
lazy from .表格件 import 填表头,时间在跑,总跨度
lazy from .滚动分页 import 滚动分页
lazy from .样式_统计 import 样式模块,所有样式

__all__=['统计视图']


class 控件标签(span):
    '页脚一行控件的标签'
    def __init__(自身,文本:str):
        '只有文字不同'
        super().__init__({'class':'controlLabel','data-dsh-css':样式模块},文本)


class 工具钮(button):
    '页脚和更早一页的普通按钮'
    def __init__(自身,文本:str,按下:可调用):
        '动作由调用方给'
        super().__init__({
            'class':'button',
            'data-dsh-css':样式模块,
            'type':'button',
            '被点击时':按下,
        },文本)


class 统计视图(组件):
    '当前会话的统计表。滚到顶加载更早一轮，已画出的行留在原地'
    __样式表__=所有样式
    需要页面能力=True#定时刷新、剪贴板与页脚控件
    必需份额=(
        '统计','统计投影','用量投影','loadOlder','loadImage',
    )
    __监听事件__=(统计变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地状态，节点全由 渲染 造'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.视图=建视图状态()
        自身.现在=当前毫秒()
        自身.定时=None
        自身.分页=滚动分页(自身.属性,自身.刷新,自身.当前轮次取)
        自身.当前轮次=[]
        自身.图片状态={}
        自身.图片定时=None
        自身.灯箱=None
        自身.复制反馈={}
        自身.复制定时={}

    def 读统计(自身)->object:
        '读当前快照'
        return 自身.属性['统计'].读快照()

    def 当前轮次取(自身)->list:
        '分页读这一轮已画的轮次'
        return 自身.当前轮次

    def 轮次开着(自身,回合号:object,最新:object)->bool:
        '显式状态优先，否则用当前模式'
        显式=自身.视图['openTurns'].get(回合号)
        if 显式 is None:
            return 默认展开(自身.视图['mode'],回合号,最新)
        return 显式 is True

    def 渲染(自身)->object:
        '整页根。统计表自己的滚动区在根内，页脚开关在下面'
        #有进行中的步就每秒跳一次钟
        快照=自身.读统计() or 空统计快照
        轮次=list(快照.轮次)
        最新=None if len(轮次)==0 else 轮次[-1].回合
        自身.当前轮次=轮次
        视图=自身.视图
        全开=len(轮次)>0 and all(
            自身.轮次开着(回合.回合,最新) for 回合 in 轮次
        )
        有进行=any(
            时间在跑(回合.成度量()) or any(时间在跑(步骤.成度量()) for 步骤 in 回合.步骤)
            for 回合 in 轮次
        )
        if 有进行 and 自身.定时 == None:
            自身.现在=当前毫秒()
            自身.定时=线程调度器.排间隔(1000,自身.跳动)
        if not 有进行:
            自身.停时钟()
        #合计优先用宿主投影，没有再加已加载的窗口
        全量=None
        if 视图['showTotals']:
            全量=投影合计(
                自身.属性['统计投影'].取快照(),
                自身.属性['用量投影'].取快照(),
            )
        合计=全量
        if 合计 is None and 视图['showTotals'] and len(轮次)>0:
            合计=汇总合计(轮次)
        #上下文增量是这一轮相对上一轮的差
        轮增量={}
        if 视图['showContextDelta']:
            先前=None
            for 回合 in 轮次:
                上下文档=回合上下文(回合,视图['contextMode'])
                if 是数(先前) and 是数(上下文档) and 上下文档!=先前:
                    轮增量[回合.回合]=上下文档-先前
                if 是数(上下文档):
                    先前=上下文档
        #按最长墙钟当刻度，再画出每一轮
        轮刻度=0
        for 回合 in 轮次:
            跨度值=总跨度(回合.成度量(),自身.现在)
            if 跨度值 is not None and 跨度值>轮刻度:
                轮刻度=跨度值
        可悬停=自身.悬停可用()
        可复制=自身.剪贴板可用()
        回答坑表=自身.收集回答坑(轮次,最新)
        列组,表头=填表头()
        表体行=[]
        for 回合 in 轮次:
            回合号=回合.回合
            状态=自身.步状态(回合号)
            交互=自身.造交互(回合号,最新,可悬停,可复制)
            增量=None
            if 视图['showContextDelta']:
                增量=轮增量.get(回合号)
            表体行.extend(放轮次(
                回合,自身.轮次开着(回合号,最新),状态,自身.现在,轮刻度,
                视图['contextMode'],视图['showEvents'],视图['showContextDelta'],
                增量,自身.绑定切详情(回合号),自身.绑定改步(回合号),
                交互,回答坑表,
            ))
        #没有轮次就给说明；有合计就放进表尾
        滚动子=[]
        if len(轮次)>0:
            滚动子.append(自身.造更早())
        else:
            滚动子.append(div(
                {'class':'empty','data-dsh-css':样式模块},
                '当前窗口里还没有可以测量的步骤。',
            ))
        表子=[列组,表头,tbody({'data-dsh-css':样式模块},*表体行)]
        if 合计 is not None:
            表子.append(tfoot(
                {'data-dsh-css':样式模块},
                放合计(合计,全量 is not None,自身.现在),
            ))
        滚动子.append(table(
            {'class':'table','data-dsh-css':样式模块,'aria-label':'统计'},
            *表子,
        ))
        滚动=div(
            {
                'class':'scroll',
                'data-dsh-css':样式模块,
                'role':'region',
                'aria-label':'统计',
                'tabIndex':0,
                'data-统计滚动':'',
                '滚动中时':自身.分页.滚动时,
            },
            *滚动子,
        )
        根子=[滚动,自身.造工具栏(len(轮次),快照,全开)]
        灯箱坑=自身.取坑(自身.灯箱标识())
        if 灯箱坑 is not None:
            根子.append(灯箱坑)
        return div({
            'class':'root',
            'data-dsh-css':样式模块,
            'data-conversation-composer-overlay':'',
        },*根子)

    def 造更早(自身)->object:
        '表格上方的更早历史控件'
        if 自身.分页.正在加载:
            子=[span(
                {'class':'olderStatus','data-dsh-css':样式模块,'role':'status'},
                '正在加载更早的轮次…',
            )]
        elif 自身.分页.已耗尽:
            子=[span(
                {'class':'olderStatus','data-dsh-css':样式模块},
                '已经是最早的记录',
            )]
        else:
            子=[工具钮(
                '加载失败，重试' if 自身.分页.加载失败 else '加载更早',
                自身.分页.点击_更早按钮,
            )]
        return div({'class':'older','data-dsh-css':样式模块},*子)

    def 造工具栏(自身,轮数:int,快照:object,全开:bool)->object:
        '摘要、页脚开关、口径与展开全部'
        控件子=[]

        def 开关一行(标签:str,标识:str):
            '页脚一个开关：标签在前，开关的坑在后'
            控件子.append(控件标签(标签))
            坑=自身.取坑(标识)
            if 坑 != None:
                控件子.append(坑)

        开关一行('显示合计行','合计开关')
        开关一行('显示事件行（含压缩）','事件开关')
        开关一行('显示上下文增量','增量开关')
        控件子.append(控件标签('上下文口径'))
        口径子=[]
        口径坑=自身.取坑('口径')
        if 口径坑 != None:
            口径子.append(口径坑)
        控件子.append(span({'class':'contextMode','data-dsh-css':样式模块},*口径子))
        控件=div({'class':'controls','data-dsh-css':样式模块},*控件子)
        摘要=span(
            {'class':'summary','data-dsh-css':样式模块},
            f'{轮数} 轮 · {快照.步数} 步',
        )
        if 轮数>0:
            全钮=工具钮(
                '折叠全部' if 全开 else '展开全部',
                自身.绑定切换全部(全开),
            )
        else:
            全钮=button(
                {'class':'buttonOff','data-dsh-css':样式模块,'type':'button','disabled':True},
                '展开全部',
            )
        return div({'class':'toolbar','data-dsh-css':样式模块},摘要,控件,全钮)

    def 收集回答坑(自身,轮次:list,最新:object)->dict:
        '已展开步骤的回答挂载点。子组件的坑由渲染器先建好，这里只取'
        表={}
        for 回合 in 轮次:
            回合号=回合.回合
            if not 自身.轮次开着(回合号,最新):
                continue
            状态=自身.步状态(回合号)
            for 步骤 in 步骤切片(回合,状态)['shown']:
                if (状态.get('open') or {}).get(步骤.步骤) is not True:
                    continue
                if not isinstance(步骤.回答正文,str):
                    continue
                键=f'{回合号}:{步骤.步骤}'
                坑=自身.取坑(键)
                if 坑 != None:
                    表[键]=坑
        return 表

    def 灯箱标识(自身)->str:
        '灯箱子组件的标识。换了图就是新的一份'
        if 自身.灯箱 is None:
            return '灯箱'
        return '灯箱 '+str(自身.灯箱['src'])

    def 子组件(自身)->tuple:
        '页脚控件、展开步骤的回答正文和打开中的图片灯箱'
        快照=自身.读统计() or 空统计快照
        轮次=list(快照.轮次)
        最新=None if len(轮次)==0 else 轮次[-1].回合
        视图=自身.视图
        #页脚开关和上下文口径
        项=[
            ('合计开关',开关,{
                'checked':视图['showTotals'],
                'label':'显示合计行',
                'onChange':自身.改开关('合计开关'),
            }),
            ('事件开关',开关,{
                'checked':视图['showEvents'],
                'label':'显示事件行（含压缩）',
                'onChange':自身.改开关('事件开关'),
            }),
            ('增量开关',开关,{
                'checked':视图['showContextDelta'],
                'label':'显示上下文增量',
                'title':'相对同轮上一步的提示词增量；负值表示上下文减少（如压缩）',
                'onChange':自身.改开关('增量开关'),
            }),
            ('口径',分段控件,{
                'id':'stats-context-mode',
                'value':视图['contextMode'],
                'label':'上下文口径',
                'options':[
                    {'value':'latest','label':'最新','title':'轮次行显示最后一步的提示词大小（最终上下文）；合计行始终为累计值'},
                    {'value':'cumulative','label':'累计','title':'轮次行显示该轮各步提示词大小之和（累计处理量）；合计行始终为累计值'},
                ],
                'onChange':自身.改口径,
            }),
        ]
        #已展开且有回答正文的步骤各挂一块 Markdown
        for 回合 in 轮次:
            回合号=回合.回合
            if not 自身.轮次开着(回合号,最新):
                continue
            状态=自身.步状态(回合号)
            for 步骤 in 步骤切片(回合,状态)['shown']:
                if (状态.get('open') or {}).get(步骤.步骤) is not True:
                    continue
                正文=步骤.回答正文
                if not isinstance(正文,str):
                    continue
                键=f'{回合号}:{步骤.步骤}'
                项.append((键,Markdown文本,{
                    'text':正文,
                    'codeLabels':{
                        'copyLabel':'复制',
                        'copiedLabel':'已复制',
                        'toolbarLabels':{
                            'codeLabel':'代码块',
                            'wrapLabel':'自动换行',
                            'unwrapLabel':'不换行',
                        },
                    },
                }))
        #灯箱开着就再挂一张
        if 自身.灯箱 != None:
            项.append((自身.灯箱标识(),图像灯箱,{
                'src':自身.灯箱['src'],
                'alt':自身.灯箱['alt'],
                'labels':{'dialog':'图片预览','close':'关闭图片预览'},
                'onClose':自身.关灯,
            }))
        return tuple(项)

    def 改开关(自身,标识:str)->可调用:
        '每个页脚开关一个只认自己的回调'
        def 变更(下一:object):
            '开关给出下一态'
            if 标识=='合计开关':
                自身.改视图({'showTotals':下一 is True})
            elif 标识=='事件开关':
                自身.改视图({'showEvents':下一 is True})
            else:
                自身.改视图({'showContextDelta':下一 is True})
        return 变更

    def 改口径(自身,下一:str):
        '换上下文口径'
        自身.改视图({'contextMode':下一})

    def 改视图(自身,补丁:dict):
        '合并页脚和展开状态后刷新'
        下一视图=dict(自身.视图)
        下一视图.update(补丁)
        自身.视图=下一视图
        自身.刷新()

    def 切换轮次(自身,回合号:object,最新:object):
        '点一轮：在默认展开之上翻转'
        开=自身.视图['openTurns'].get(回合号)
        if 开 is None:
            开=默认展开(自身.视图['mode'],回合号,最新)
        展开表=dict(自身.视图['openTurns'])
        展开表[回合号]=not 开
        自身.改视图({'openTurns':展开表})

    def 切换全部(自身,全开:bool):
        '展开全部或折叠全部，并忘掉逐轮覆盖'
        自身.改视图({'openTurns':{},'mode':'none' if 全开 else 'all'})

    def 步状态(自身,回合号:object)->dict:
        '这一轮的步骤展开、筛选和换行'
        return 自身.视图['stepViews'].get(回合号) or 空步视图

    def 改步(自身,回合号:object,补丁:dict):
        '合并这一轮的步骤视图'
        状态=dict(自身.步状态(回合号))
        状态.update(补丁)
        if 'open' in 补丁 and isinstance(补丁['open'],dict) and isinstance(自身.步状态(回合号).get('open'),dict):
            展开格=dict(自身.步状态(回合号)['open'])
            展开格.update(补丁['open'])
            状态['open']=展开格
        步骤视图表=dict(自身.视图['stepViews'])
        步骤视图表[回合号]=状态
        自身.改视图({'stepViews':步骤视图表})

    def 切换详情(自身,回合号:object,步号:object):
        '展开或收起这一步的工具详情'
        状态=自身.步状态(回合号)
        展开格=dict(状态.get('open') or {})
        展开格[步号]=展开格.get(步号) is not True
        自身.改步(回合号,{'open':展开格})

    def 绑定切详情(自身,回合号:object)->可调用:
        '每一轮一个只认步号的回调'
        def 切(步号:object):
            '切到这一步'
            自身.切换详情(回合号,步号)
        return 切

    def 绑定改步(自身,回合号:object)->可调用:
        '每一轮一个只认补丁的回调'
        def 改(补丁:dict):
            '合并到这一轮'
            自身.改步(回合号,补丁)
        return 改

    def 绑定切换(自身,回合号:object,最新:object)->可调用:
        '每一轮一个只认自己的展开回调'
        def 点击_行(事件:object|None=None):
            '点整行或行首按钮'
            if 事件 != None and hasattr(事件,'stopPropagation'):
                事件.stopPropagation()
            自身.切换轮次(回合号,最新)
        return 点击_行

    def 绑定切换全部(自身,全开:bool)->可调用:
        '页脚展开全部或折叠全部'
        def 点击_页脚按钮(事件:object|None=None):
            '点页脚按钮'
            自身.切换全部(全开)
        return 点击_页脚按钮

    def 造交互(自身,回合号:object,最新:object,可悬停:bool,可复制:bool)->dict:
        '这一轮的全部回调与图片状态'
        状态=自身.图片状态(回合号)
        切换=自身.绑定切换(回合号,最新)

        def 进入():
            '悬停进入'
            自身.延后预览(回合号,True)

        def 离开():
            '悬停离开'
            自身.延后预览(回合号,False)

        def 点击_图片丸(附件:object,名:str):
            '点击_缩略图片丸看第一张'
            自身.打开图片(回合号,附件,名)

        def 点击_缩略图(地址:object,名:str):
            '点缩略图看大图'
            自身.灯箱={'src':地址,'alt':名}
            自身.刷新()

        def 重试():
            '失败后重来一次'
            状态['状']='idle'
            自身.刷新()

        return {
            '切换':切换,
            '图片状态':状态,
            '可悬停':可悬停,
            '加载图':自身.属性.get('loadImage'),
            '进入':进入,
            '离开':离开,
            '点击_图片丸':点击_图片丸,
            '点击_缩略图':点击_缩略图,
            '重试':重试,
            '可复制':可复制,
            '复制':自身.复制,
            '复制反馈':自身.复制反馈文字,
        }

    def 图片状态(自身,回合号:object)->dict:
        '一轮的加载状态与预览开合'
        状态=自身.图片状态.get(回合号)
        if 状态 == None:
            状态={'状':'idle','预览开':False}
            自身.图片状态[回合号]=状态
        return 状态

    def 延后预览(自身,回合号:object,开:bool):
        '悬停进出都晚一点落定，给指针穿过间隙留时间'
        自身.取消图片定时()

        def 到点():
            '计时到点才真正开或关'
            自身.图片定时=None
            状态=自身.图片状态(回合号)
            if 状态['预览开']!=开:
                状态['预览开']=开
                自身.刷新()

        自身.图片定时=线程调度器.排期(图片预览延迟,到点)

    def 取消图片定时(自身):
        '撤销上一颗悬停计时'
        if 自身.图片定时 == None:
            return
        自身.图片定时()
        自身.图片定时=None

    def 打开图片(自身,回合号:object,附件:object,名:str):
        '取到地址就开大图，取不到留一个失败态'
        状态=自身.图片状态(回合号)
        状态['状']='loading'
        加载=自身.属性.get('loadImage')
        try:#取地址
            地址=加载(附件)#宿主给的图片地址
        except Exception:#取不到
            状态['状']='failed'
            自身.刷新()
            return
        状态['状']='idle'
        自身.灯箱={'src':地址,'alt':名}
        自身.刷新()

    def 关灯(自身):
        '图片灯箱关闭'
        自身.灯箱=None
        自身.刷新()

    def 复制(自身,键:object,文本:str):
        '写剪贴板并按结果给一次反馈'
        成功=自身.属性['页面能力'].写剪贴板(文本)
        自身.复制反馈[键]='已复制' if 成功 else '复制失败'
        旧=自身.复制定时.get(键)
        if 旧 != None:
            旧()

        def 复位():
            '过一会儿恢复成复制'
            自身.复制定时.pop(键,None)
            自身.复制反馈.pop(键,None)
            自身.刷新()

        自身.复制定时[键]=线程调度器.排期(复制反馈毫秒,复位)
        自身.刷新()

    def 复制反馈文字(自身,键:object)->str:
        '复制按钮这一轮的文案'
        return 自身.复制反馈.get(键,'复制')

    def 悬停可用(自身)->bool:
        '触摸设备不挂悬停预览'
        return 自身.属性['页面能力'].媒体查询命中('(hover: hover)') is True

    def 剪贴板可用(自身)->bool:
        '宿主没有剪贴板接口时不画复制按钮'
        #原来为了问一句「有没有剪贴板」，先把 页面能力.会话._窗口 整个掏出来。
        #问一句话就把窗户拆走，这门面是给谁看的。已斩，走门面。
        return 自身.属性['页面能力'].剪贴板可用()

    def 停时钟(自身):
        '进行中的行不再每秒刷新'
        if 自身.定时 == None:
            return
        自身.定时()
        自身.定时=None

    def 跳动(自身):
        '进行中的条每秒用一次当前时间'
        自身.现在=当前毫秒()
        自身.刷新()

    def 拆除(自身):
        '停时钟、撤预览计时，再走基类'
        自身.停时钟()
        自身.取消图片定时()
        for 句柄 in 自身.复制定时.values():
            句柄()
        自身.复制定时={}
        自身.复制反馈={}
        super().拆除()
