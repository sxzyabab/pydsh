'索引源对话框与安装确认。两张都登记在 shell.overlay 上，开关与选择都读发现存储'
from __future__ import annotations
lazy from pywebbridge.元素 import button,code,dd,div,dl,dt,form,li,p,span,ul
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 模态规格,模态样式模块
lazy from ...ui_基础界面组件 import 模态样式表
lazy from ...ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式表
lazy from ...ui_基础界面组件 import 受控输入规格,受控输入
lazy from ...ui_基础界面组件 import 输入样式表
lazy from ...ui_基础界面组件 import 组件
lazy from ..市场.市场存储 import 发现变了,源地址无效,源重复,源不可保存
lazy from .呈现 import 条目标题,索引标签,来源事实
lazy from .发现浏览 import 图标边,市场图标,悬停说明,样式模块,读状态

__all__=['索引源对话框','安装确认对话框']


class 索引源对话框(组件):
    '列出索引源，并添加新的地址。草稿写在实例上，提交时才写进发现存储'
    __样式表__=(*模态样式表,*按钮样式表,*输入样式表)
    __监听事件__=(发现变了,)#索引源列表与保存状态由发现存储广播

    def __init__(自身,属性:object=None,**关键字参数:object):
        '草稿从存储当前值开始，之后由输入事件改写实例上这一份'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        状态=读状态(自身.属性)
        自身.草稿='' if not isinstance(状态,dict) else (状态.get('draft') or '')

    def 改草稿(自身,文字:str):
        '草稿只留在实例上。每敲一个字都写存储会广播，把正在打字的输入框整棵换掉'
        自身.草稿=文字

    def 渲染(自身)->object:
        '没在编辑时交一个不占布局的空壳'
        # 没在编辑时不占布局
        状态=读状态(自身.属性)
        if not isinstance(状态,dict) or 状态.get('editing') is not True:
            return span({'style':'display:contents'})
        面=自身.属性
        行们=[自身.索引源行(索引,状态) for 索引 in 状态.get('indexes') or []]
        # 已有源、添加表单、失败和第三方提示
        def 提交(事件:object=None):
            '先把草稿写进存储，再请控制器添加'
            if 事件 != None:
                事件.preventDefault()
            if 面.get('editDraft') is not None:
                面['editDraft'](自身.草稿)
            if 面.get('addSource') is not None:
                面['addSource']()

        框规格=受控输入规格(
            文本=自身.草稿,类名='输入框 grow',占位='https://example.com/index.json',
            无障碍名='索引 URL',无效=状态.get('sourceFailure') is not None,
            附加属性={'data-dsh-css':样式模块,'data-modal-autofocus':''},
        )
        体子=[]
        if len(行们)>0:
            体子.append(ul({
                'class':'sourceList',
                'data-dsh-css':样式模块,
                'aria-label':'已添加的索引源',
            },*行们))
        体子.append(form({
            'class':'sourceForm','data-dsh-css':样式模块,'被提交时':提交,
        },
            受控输入(框规格,输入中时=受控输入.交给变更文本(自身.改草稿)),
            button({
                'type':'submit',
                'class':'按钮 primary sm',
                'data-dsh-css':'button',
                'disabled':状态.get('saving') is True or 自身.草稿.strip()=='',
            },具名图标.加号16({'size':13}),span({},'添加')),
        ))
        if 状态.get('sourceFailure') is not None:
            失败=状态.get('sourceFailure')
            if isinstance(失败,源地址无效):
                失败文='请使用 http 或 https 地址，且不要包含用户名、密码或 # 片段'
            elif isinstance(失败,源重复):
                失败文='已添加过这个索引源'
            elif isinstance(失败,源不可保存):
                失败文='当前环境无法保存索引源'
            else:
                失败文='无法保存索引源'
            体子.append(p({
                'class':'error','data-dsh-css':样式模块,'role':'alert',
            },失败文))
        体子.append(p({
            'class':'notice','data-dsh-css':样式模块,'role':'note',
        },'索引由第三方提供。只添加你信任的来源：其中的插件安装后以你的权限运行'))
        # 交回索引源对话框
        框规格=模态规格.从份额({
            'open':True,
            'onClose':面.get('toggleSources'),
            'title':'索引源',
            'closeLabel':'关闭',
            'description':'插件索引以一个索引文件的 URL 提供，「发现」从这里列出的索引浏览插件',
            'class':'dialog',
            'children':div({'class':'dialogBody','data-dsh-css':样式模块},*体子),
        })
        return div({'class':'root','data-dsh-css':模态样式模块},
            *框规格.拼对话框(自身.点击_关闭按钮))

    def 索引源行(自身,索引:dict,状态:dict)->object:
        '标题、地址、错误和移除'
        主子=[
            span({'class':'strong','data-dsh-css':样式模块},索引标签(索引)),
            span({'class':'meta','data-dsh-css':样式模块},索引.get('url') or ''),
        ]
        if 索引.get('error') is not None:
            主子.append(span({'class':'sourceError','data-dsh-css':样式模块},str(索引.get('error'))))
        网址=索引.get('url')

        def 移除(事件:object=None,网址:object=网址):
            '去掉这个索引源'
            面=自身.属性
            if 面.get('removeSource') is not None:
                面['removeSource'](网址)

        锚名='--dsh-source-remove-'+str(id(索引))#同一轮同一个索引源写同一个锚名
        return li({'class':'sourceRow','data-dsh-css':样式模块},
            div({'class':'main','data-dsh-css':样式模块},*主子),
            span({'class':'tipHost','data-dsh-css':样式模块},
                按钮(图标=具名图标.垃圾桶16({'size':13}),变体='ghost',尺寸='sm',
                    禁用=状态.get('saving') is True,按下=移除,
                    无障碍名=f'移除 {"" if 网址 is None else 网址}'),
                悬停说明(锚名,'移除'),
                样式={'anchor-name':锚名},
            ),
        )

    def 点击_关闭按钮(自身,事件:object=None):
        '关闭钮与遮罩都走同一回调'
        面=自身.属性
        if 面.get('toggleSources') is not None:
            面['toggleSources']()


class 安装确认对话框(组件):
    '安装前的确认。条目、版本事实与两条风险说明'
    __样式表__=(*模态样式表,*按钮样式表)

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只存图标失败记录'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.图标失败={}

    def 渲染(自身)->object:
        '条目头、事实表、两条风险说明与两颗按钮'
        # 图标、标题和版本
        选择=自身.属性['选择']
        条目=选择['entry']
        版本=选择['version']
        标题=条目标题(条目)
        面=自身.属性

        def 失败了(事件:object=None,名称:object=条目.get('name'),地址:object=条目.get('icon')):
            '记下失败的地址，下次用默认画稿'
            自身.图标失败[名称]=地址
            自身.刷新()

        头=div({'class':'confirmHead','data-dsh-css':样式模块},
            span({'class':'icon','data-dsh-css':样式模块,'aria-hidden':'true'},
                市场图标(条目.get('icon'),图标边,自身.图标失败.get(条目.get('name')),失败了)),
            div({'class':'main','data-dsh-css':样式模块},
                span({'class':'strong','data-dsh-css':样式模块},标题),
                span({'class':'meta','data-dsh-css':样式模块},版本.get('version') or ''),
            ),
        )
        # 作者和来源，以及不兼容与权限提示
        表子=[]
        if 条目.get('author') is not None:
            表子.append(自身.事实('作者',条目.get('author')))
        for 事实 in 来源事实(条目.get('name') or '',版本):
            if 事实.种类=='package':
                种类文='软件包'
            elif 事实.种类=='registry':
                种类文='注册表'
            elif 事实.种类=='repository':
                种类文='仓库'
            elif 事实.种类=='commit':
                种类文='提交'
            elif 事实.种类=='directory':
                种类文='目录'
            else:
                raise KeyError(事实.种类)
            表子.append(自身.代码事实(种类文,事实.显示值))
        体子=[头,dl({'class':'facts','data-dsh-css':样式模块},*表子)]
        兼容=版本.get('compatibility') or {}
        if 兼容.get('compatible') is not True:
            体子.append(自身.注意('此版本与当前 DSH 不兼容，但你已为它设置了兼容性豁免'))
        体子.append(自身.注意('插件在本机以你的权限运行。请确认你信任它的来源'))
        # 取消，或把精确安装目标交给插件页
        def 取消(事件:object=None):
            '关上确认'
            if 面.get('clearConfirm') is not None:
                面['clearConfirm']()

        def 确定(事件:object=None):
            '把精确安装目标交给插件页，再关上确认'
            目标=dict(版本.get('install') or {})
            目标['title']=标题
            目标['version']=版本.get('version')
            if 面.get('install') is not None:
                面['install'](目标)
            if 面.get('clearConfirm') is not None:
                面['clearConfirm']()

        框规格=模态规格.从份额({
            'open':True,
            'onClose':取消,
            'title':f'安装「{标题}」？',
            'closeLabel':'关闭',
            'class':'dialog',
            'children':div({'class':'dialogBody','data-dsh-css':样式模块},*体子),
            'footer':[
                按钮(子节点='取消',变体='outline',按下=取消),
                按钮(子节点='安装',变体='primary',按下=确定),
            ],
        })
        return div({'class':'root','data-dsh-css':模态样式模块},
            *框规格.拼对话框(自身.点击_关闭按钮))

    def 注意(自身,文句:str)->object:
        '带说明语气的一行提示'
        return p({'class':'notice','data-dsh-css':样式模块,'role':'note'},文句)

    def 事实(自身,名文:str,值文:object)->object:
        '一行名称和值'
        return div({'data-dsh-css':样式模块},
            dt({'data-dsh-css':样式模块},名文),
            dd({'data-dsh-css':样式模块},'' if 值文 is None else str(值文)),
        )

    def 代码事实(自身,名文:str,值文:object)->object:
        '值放在 code 里'
        return div({'data-dsh-css':样式模块},
            dt({'data-dsh-css':样式模块},名文),
            dd({'data-dsh-css':样式模块},code({},'' if 值文 is None else str(值文))),
        )

    def 点击_关闭按钮(自身,事件:object=None):
        '关闭钮走取消'
        面=自身.属性
        if 面.get('clearConfirm') is not None:
            面['clearConfirm']()
