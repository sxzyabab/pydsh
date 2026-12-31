'本地变更或某一个变更请求的差异'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,p,span
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..差异视图.变更地址 import 解析变更地址
lazy from ..差异视图.文件树面板 import 文件树面板
lazy from ..评审.评审编写 import 评审编写
lazy from ..评审.提交评审 import 提交评审
lazy from ..会话与工作树.刷新标记 import 刷新标记
lazy from .变更页公共 import 样式模块,所有样式,范围表
lazy from .变更页文件区 import 变更页文件区
lazy from .变更页评审 import 变更页评审

__all__=['变更页']


class 范围钮(button):
    '本地差异的范围按钮'
    def __init__(自身,文字:str,选中:bool,按下:可调用):
        '选中态写在 aria-pressed 上'
        属性={
            'data-dsh-css':样式模块,'class':'select','type':'button',
            '被点击时':按下,
        }
        if 选中:
            属性['aria-pressed']='true'
        super().__init__(属性,文字)


class 变更页(变更页文件区,变更页评审,组件):
    '工具栏换范围、布局和换行。文件超过累计行数后默认收起'
    __样式表__=所有样式
    需要页面能力=True#复制路径与在浏览器中打开都要窗口

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与本地视图状态'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.范围='branch'
        自身.分栏=True
        自身.换行=True
        自身.树位置='left'
        自身.差异=None
        自身.错误=None
        自身.文本={}
        自身.评论=None
        自身.来源=None

    def 取目标(自身)->dict|None:
        '地址解析出的变更来源'
        属性=自身.属性
        return 解析变更地址(属性.get('address') or 属性.get('resource') or '')

    def 是隐藏(自身)->bool:
        '页签藏着时不留内容'
        return 自身.属性.get('visibility')=='hidden'

    def 取队列(自身,目标:dict)->object|None:
        '不再把评审草稿留在这里'
        return None

    def 换范围(自身,选:str):
        '换范围并重新读取'
        自身.范围=选
        自身.差异=None
        自身.文本={}
        自身.刷新()

    def 绑范围(自身,选:str)->可调用:
        '每颗范围按钮配一个只认自己的回调'
        def 点击_范围项(事件:object|None=None):
            '换成这个范围'
            自身.换范围(选)
        return 点击_范围项

    def 点击_刷新按钮(自身,事件:object|None=None):
        '丢掉缓存再读'
        自身.差异=None
        自身.文本={}
        自身.刷新()

    def 点击_分栏按钮(自身,事件:object|None=None):
        '左右和单栏互换'
        自身.分栏=not 自身.分栏
        自身.刷新()

    def 点击_换行按钮(自身,事件:object|None=None):
        '自动换行开关'
        自身.换行=not 自身.换行
        自身.刷新()

    def 点击_文件树按钮(自身,事件:object|None=None):
        '左侧、右侧、隐藏循环'
        顺序=('left','right','hidden')
        自身.树位置=顺序[(顺序.index(自身.树位置)+1)%3]
        自身.刷新()

    def 子组件(自身)->tuple:
        '标记、文件块、文件树、评论框与提交表单'
        目标=自身.取目标()
        if 目标 is None or 自身.是隐藏():
            return ()
        自身.确保差异(目标)
        文件表=自身.取文件表()
        项=[('标记',刷新标记,{'turning':False})]
        项.extend(自身.文件子组件(目标,文件表))
        #有文件且文件树没藏才挂在旁边
        if 自身.树位置!='hidden' and len(文件表)>0:
            项.append(('树',文件树面板,自身.树份额(文件表)))
        #正在写一条评论时挂编写框
        if 自身.评论 is not None:

            def 点击_加入按钮(正文:str,钉目标:dict=目标):
                '放进主输入框'
                自身.加入(钉目标,正文)

            def 点击_发布按钮(正文:str,钉目标:dict=目标):
                '立刻发布'
                自身.发布(钉目标,正文)

            项.append(('编写',评审编写,{
                't':自身.属性.get('t'),
                'canPublish':目标['source']['kind']=='change',
                'onCancel':自身.关评论,
                'onAdd':点击_加入按钮,
                'onPublish':点击_发布按钮,
            }))
        #队列里还有待提交才挂提交表单
        队列=自身.取队列(目标)
        if 队列 is not None and len(队列.快照().get('comments') or ())>0:

            def 点击_提交按钮(正文:str,决定:str,钉目标:dict=目标,钉队列:object=队列):
                '把总结和决定交出去'
                自身.提交草稿(钉目标,钉队列,正文,决定)

            项.append(('提交',提交评审,{
                't':自身.属性.get('t'),
                'queue':队列,
                'onSubmit':点击_提交按钮,
                'onClose':自身.关提交,
            }))
        return tuple(项)

    def 工具描述(自身,是本地:bool)->object:
        '本地差异才有范围按钮。其余是刷新、分栏、换行和文件树'
        箱=[]
        if 是本地:
            for 范围名,范围文案键 in 范围表:
                箱.append(范围钮(范围文案键,自身.范围==范围名,自身.绑范围(范围名)))
        #按下态和名字跟着当前分栏、换行和文件树位置变
        钮子=[]
        标记坑=自身.取坑('标记')
        if 标记坑 is not None:
            钮子.append(标记坑)
        箱.append(div({'data-dsh-css':样式模块,'class':'tools'},
            button({
                'data-dsh-css':样式模块,'class':'tool','type':'button',
                'aria-label':'刷新变更','被点击时':自身.点击_刷新按钮,
            },*钮子),
            button({
                'data-dsh-css':样式模块,'class':'tool','type':'button',
                'aria-pressed':'true' if 自身.分栏 else 'false',
                'aria-label':'切换为左右对比' if not 自身.分栏 else '切换为单栏对比',
                '被点击时':自身.点击_分栏按钮,
            }),
            button({
                'data-dsh-css':样式模块,'class':'tool','type':'button',
                'aria-pressed':'true' if 自身.换行 else 'false',
                'aria-label':'开启自动换行' if not 自身.换行 else '关闭自动换行',
                '被点击时':自身.点击_换行按钮,
            }),
            button({
                'data-dsh-css':样式模块,'class':'tool treeToggle','type':'button',
                'aria-label':{'left':'将文件树移到右侧','right':'隐藏文件树','hidden':'在左侧显示文件树'}[自身.树位置],
                '被点击时':自身.点击_文件树按钮,
            }),
        ))
        return div({'data-dsh-css':样式模块,'class':'toolbar'},*箱)

    def 渲染(自身)->object:
        '页头与工具栏常驻。错误句或差异正文二选一'
        目标=自身.取目标()
        表={'data-dsh-css':样式模块,'class':'root'}
        if 目标 is None or 自身.是隐藏():
            表['hidden']=''
            return div(表)
        自身.确保差异(目标)
        是本地=目标['source']['kind']=='local'
        #页头和工具栏先摆上，出错就不再排差异
        页头=div(
            {'data-dsh-css':样式模块,'class':'header'},
            span({'data-dsh-css':样式模块,'class':'headerTitle'},'本地变更' if 是本地 else '变更'),
        )
        子=[页头,自身.工具描述(是本地)]
        if 自身.错误 is not None:
            子.append(自身.错误描述(目标))
            return div(表,*子)
        #没出错时左边文件树、右边差异，本地领先再补一句
        文件表=自身.取文件表()
        正文子=[]
        if 自身.树位置!='hidden' and len(文件表)>0:
            树坑=自身.取坑('树')
            if 树坑 is not None:
                正文子.append(树坑)
        正文子.append(自身.文件描述(文件表))
        子.append(div({'data-dsh-css':样式模块,'class':'body'},*正文子))
        if isinstance(自身.差异,dict) and 自身.差异.get('localAhead'):
            子.append(p(
                {'data-dsh-css':样式模块,'class':'notice'},
                '本地有 '+str(自身.差异['localAhead'])+' 个提交尚未推送，这里显示的是变更请求上的变更',
            ))
        提交坑=自身.取坑('提交')
        if 提交坑 is not None:
            子.append(提交坑)
        return div(表,*子)
