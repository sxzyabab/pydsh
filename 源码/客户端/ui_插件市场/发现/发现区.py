'发现：搜索一个插件索引，打开条目，确认后安装'
from __future__ import annotations
lazy from pywebbridge.元素 import div,p,span,ul
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 按钮
lazy from ...ui_基础界面组件 import 胶囊所有样式 as 胶囊样式表
lazy from ...ui_基础界面组件 import 标签所有样式 as 标签样式表
lazy from ...ui_基础界面组件 import 按钮所有样式 as 按钮样式表
lazy from ...ui_基础界面组件 import 状态点标记,状态点所有样式
lazy from ...ui_基础界面组件 import 输入行,输入样式表
lazy from ...ui_基础界面组件 import 模态样式表
lazy from ...ui_基础界面组件 import 组件
lazy from .发现浏览 import 发现浏览部分,读状态,未筛选,悬停说明
lazy from .发现筛选 import 发现筛选部分
lazy from .样式_发现区 import 样式模块,所有样式 as 发现区样式表
lazy from ..市场.市场存储 import 发现变了,详情变了,索引取失败,索引无效,索引已变
lazy from ..市场.插件详情区 import 插件详情区
lazy from .发现详情 import 发现详情部分
lazy from .发现对话框 import 索引源对话框,安装确认对话框

__all__=['发现区']


class 发现区(发现浏览部分,发现筛选部分,发现详情部分,组件):
    '插件页的发现标签：工具栏、列表、条目页，以及索引源与安装确认两张对话框'
    __样式表__=(
        *发现区样式表,*胶囊样式表,*标签样式表,*按钮样式表,
        *状态点所有样式,*输入样式表,*模态样式表,
    )
    __监听事件__=(发现变了,详情变了)

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只存注入面与刷新所需的状态'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已确保=False
        自身.文本=''
        自身.菜单=None
        自身.已打开=None
        自身.确认=None#待确认的安装目标：条目与版本
        自身.列表网址=None
        自身.图标失败={}
        自身.文本定时=None
        自身.刷新锚名='--dsh-market-refresh'#锚名一次算定，钮与说明写同一个字符串

    def 请求确认(自身,条目:object,版本:object):
        '记下要确认的安装目标并重铺'
        自身.确认={'entry':条目,'version':版本}
        自身.刷新()

    def 清确认(自身):
        '关上安装确认'
        自身.确认=None
        自身.刷新()

    def 确认标识(自身)->str|None:
        '确认对话框的标识。换了条目或版本就换一份实例'
        if 自身.确认 is None:
            return None
        选择=自身.确认
        return '确认|'+str(选择['entry'].get('name'))+'|'+str(选择['version'].get('version'))

    def 同步列表(自身)->dict|None:
        '换索引时清掉查询文字、开着的菜单与打开的条目'
        列表=自身.当前列表()
        网址=None if 列表 is None else 列表.get('url')
        if 自身.列表网址!=网址:
            自身.列表网址=网址
            自身.文本='' if 列表 is None else ((列表.get('query') or {}).get('text') or '')
            自身.菜单=None
            自身.已打开=None
        return 列表

    def 搜索标识(自身)->str:
        '搜索实例的标识。换索引才换实例，打字不换，输入节点与光标都留住'
        return '搜索'+str(自身.列表网址)

    def 打开条目(自身,列表:dict|None)->dict|None:
        '已打开的条目。名单里还在就用最新那一份，安装状态变了才跟上'
        已开=自身.已打开
        if 已开 is None:
            return None
        值=(列表 or {}).get('value')
        for 项 in (值 or {}).get('entries') or []:
            if 项.get('name')==已开.get('name'):
                return 项
        return 已开

    def 子组件(自身)->tuple:
        '搜索、开着的工具栏菜单、条目页正文，以及两张对话框'
        # 列表页才挂搜索和菜单
        状态=读状态(自身.属性)
        if not isinstance(状态,dict):
            状态={}
        列表=自身.同步列表()
        声明=[]
        if 列表 is not None and 自身.已打开 is None:
            声明.append((自身.搜索标识(),输入行,{
                'value':自身.文本,
                'placeholder':'搜索插件',
                'class':'search',
                'aria-label':'搜索插件',
                'onInput':自身.改文本,
            }))
            声明.extend(自身.菜单声明(状态,列表))
        # 打开条目时换成详情，编辑和确认各挂一张对话框
        if 列表 is not None and 自身.已打开 is not None:
            条目=自身.打开条目(列表)
            声明.append((自身.详情标识(条目,列表),插件详情区,{
                'request':自身.详情请求(条目,列表),
                'loadDetail':自身.属性.get('loadDetail'),
                'retryDetail':自身.属性.get('retryDetail'),
                'detailImage':自身.属性.get('detailImage'),
                '详情存储':自身.属性['详情存储'],
            }))
        if 状态.get('editing') is True:
            声明.append(('源对话框',索引源对话框,{
                '发现存储':自身.属性['发现存储'],
                'toggleSources':自身.属性.get('toggleSources'),
                'editDraft':自身.属性.get('editDraft'),
                'addSource':自身.属性.get('addSource'),
                'removeSource':自身.属性.get('removeSource'),
            }))
        if 自身.确认 is not None:
            声明.append((自身.确认标识(),安装确认对话框,{
                '选择':自身.确认,
                '关闭确认':自身.清确认,
                '安装':自身.属性.get('install'),
            }))
        return tuple(声明)

    def 渲染(自身)->object:
        '工具栏、分类、列表或条目页，末尾接两张对话框的坑'
        # 第一次进来向宿主要索引
        属性=自身.属性
        if 自身.已确保 is not True and 属性.get('ensure') is not None:
            自身.已确保=True
            属性['ensure']()
        状态=读状态(属性)
        if not isinstance(状态,dict):
            状态={'status':'idle'}
        列表=自身.同步列表()
        # 打开条目画详情，否则画工具栏和列表
        块=[]
        if 列表 is not None and 自身.已打开 is not None:
            块.extend(自身.详情块(自身.打开条目(列表),列表))
        else:
            块.append(自身.计算工具栏(状态,列表))
            if 状态.get('status')=='error':
                块.append(自身.失败行('无法读取索引源',属性.get('reload')))
            elif 列表 is None:
                if 状态.get('status') in ('idle','loading'):
                    块.append(自身.列表骨架('正在读取索引'))
                else:
                    块.append(自身.空状态(属性))
            else:
                块.extend(自身.计算列表(列表))
        # 源对话框和安装确认接在末尾
        源坑=自身.取坑('源对话框')
        if 源坑 is not None:
            块.append(源坑)
        确认标识=自身.确认标识()
        确认坑=自身.取坑(确认标识) if 确认标识 is not None else None
        if 确认坑 is not None:
            块.append(确认坑)
        return div({
            'class':'section',
            'data-dsh-css':样式模块,
            'data-plugin-tab':'discover',
        },*块)

    def 计算工具栏(自身,状态:dict,列表:dict|None)->object:
        '索引、搜索、标签、排序与刷新'
        工具子=[自身.市场位(状态,列表)]
        if 列表 is not None:
            工具子.append(自身.搜索行())
            声明=自身.声明(列表)
            查询=列表.get('query') or {}
            if len(声明.标签)>0:
                工具子.append(自身.标签位(查询))
            排序项,排序名,有方向=自身.排序材料(列表)
            工具子.append(自身.排序位(排序名))
            工具子.append(自身.刷新钮(列表))
        return div({'class':'toolbar','data-dsh-css':样式模块},*工具子)

    def 市场位(自身,状态:dict,列表:dict|None)->object:
        '菜单开着时是菜单坑，收着时是那颗索引钮'
        if 自身.菜单=='market':
            坑=自身.取坑('市场菜单')
            if 坑 is not None:
                return 坑
        return 自身.市场按钮(状态,列表)

    def 标签位(自身,查询:dict)->object:
        '标签菜单开着时是菜单坑'
        if 自身.菜单=='filter':
            坑=自身.取坑('标签菜单')
            if 坑 is not None:
                return 坑
        return 自身.标签按钮(list(查询.get('labels') or []))

    def 排序位(自身,排序名:str)->object:
        '排序菜单开着时是菜单坑'
        if 自身.菜单=='sort':
            坑=自身.取坑('排序菜单')
            if 坑 is not None:
                return 坑
        return 自身.排序按钮(排序名)

    def 搜索行(自身)->object:
        '放大镜与搜索坑'
        return div({'class':'searchRow','data-dsh-css':样式模块},
            具名图标.检索16({'size':14}),
            自身.取坑(自身.搜索标识()),
        )

    def 刷新钮(自身,列表:dict)->object:
        '刷新当前索引，读的时候换成转圈'
        忙=列表.get('status')=='loading' and 列表.get('value') is not None
        图=状态点标记(状态='ongoing') if 忙 else 具名图标.刷新16({'size':16})
        return span({'class':'tipHost','data-dsh-css':样式模块},
            按钮(图标=图,变体='ghost',尺寸='sm',禁用=列表.get('status')=='loading',
                无障碍名='刷新',按下=自身.属性.get('refresh'),
                额外属性={'aria-busy':'true' if 忙 else 'false'}),
            悬停说明(自身.刷新锚名,'刷新'),
            样式={'anchor-name':自身.刷新锚名},
        )

    def 计算列表(自身,列表:dict)->list:
        '分类行、失败行、列表或空句，以及更多'
        # 有分类就先放分类行
        块=[]
        声明=自身.声明(列表)
        查询=列表.get('query') or {}
        if len(声明.分类)>0:
            块.append(自身.分类行(查询,声明))
        # 失败、加载、空或卡片，末尾是更多
        值=列表.get('value')
        if 列表.get('failure') is not None:
            代码=列表.get('failure')
            if isinstance(代码,索引无效):
                文字='此索引的格式无效'
            elif isinstance(代码,索引已变):
                文字='此索引在加载过程中发生了变化'
            elif isinstance(代码,索引取失败):
                文字='无法读取此索引'
            else:
                文字='无法读取此索引'
            块.append(自身.失败行(文字,自身.属性.get('retry')))
        if 值 is None:
            if 列表.get('status')=='loading':
                块.append(自身.列表骨架('正在读取索引'))
        elif 值.get('total')==0:
            文='此索引没有插件' if 未筛选(列表.get('answered')) else '没有符合条件的插件'
            块.append(p({'class':'muted','data-dsh-css':样式模块},文))
        else:
            卡片=[自身.条目卡片(条目,声明.标签) for 条目 in 值.get('entries') or []]
            列属性={'class':'cards','data-dsh-css':样式模块}
            if 列表.get('status')=='loading':
                列属性['aria-busy']='true'
            块.append(ul(列属性,*卡片))
            if 值.get('nextOffset') is not None:
                块.append(按钮('显示更多',变体='outline',尺寸='sm',附加类='more',
                    禁用=列表.get('status')!='ready',按下=自身.属性.get('more')))
        return 块

    def 点击_返回(自身,事件:object=None):
        '回到列表，查询保持不变'
        自身.已打开=None
        自身.刷新()

    def 拆除(自身):
        '停掉还没到点的搜索定时，再走外壳'
        if 自身.文本定时 is not None:
            自身.文本定时.cancel()
            自身.文本定时=None
        super().拆除()
