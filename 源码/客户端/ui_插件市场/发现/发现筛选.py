'发现页的工具栏：索引菜单、搜索、标签、排序和分类'
from __future__ import annotations
lazy import threading
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,span
lazy from ...ui_基础界面组件 import 描边图标集
lazy from ...ui_基础界面组件 import 菜单
lazy from ...ui_基础界面组件 import 按钮,胶囊标记
lazy from .呈现 import 带文本,显示声明,索引标签
lazy from .发现浏览 import 文本延迟秒,排序菜单标识,样式模块,读状态

__all__=['发现筛选部分']


@数据类(frozen=True)
class 声明组:
    '分类、标签和排序键三份已排序声明'
    分类:list
    标签:list
    排序键:list


class 发现筛选部分:
    '搜索、分类、标签与排序，以及索引源菜单'
    def 当前列表(自身)->dict|None:
        '整份发现状态里的列表段'
        状态=读状态(自身.属性)
        if not isinstance(状态,dict):
            return None
        列表=状态.get('listing')
        return 列表 if isinstance(列表,dict) else None

    def 市场名(自身,状态:dict,列表:dict|None)->str:
        '当前索引的显示名。还没有列表时用选中的索引'
        网址=None if 列表 is None else 列表.get('url')
        if 网址 is None:
            网址=状态.get('selected')
        选中={'url':网址}
        for 索引 in 状态.get('indexes') or []:
            if 索引.get('url')==网址:
                选中=索引
        return 索引标签(选中)

    def 市场按钮(自身,状态:dict,列表:dict|None)->object:
        '索引切换钮'
        名=自身.市场名(状态,列表)
        return 按钮(子节点=[
                span({'class':'marketName','data-dsh-css':样式模块},名),
                描边图标集.下箭头({'size':12}),
            ],变体='ghost',尺寸='sm',附加类='marketButton',
            按下=自身.点击_市场按钮,无障碍名=f'切换插件索引，当前为 {名}',
            额外属性={
                'aria-haspopup':'menu',
                'aria-expanded':'true' if 自身.菜单=='market' else 'false',
            })

    def 标签按钮(自身,已选:list)->object:
        '标签菜单钮'
        文='标签' if len(已选)==0 else f'标签 · {str(len(已选))}'
        return 按钮(子节点=文,变体='ghost',尺寸='sm',按下=自身.点击_标签按钮,
            额外属性={
                'aria-haspopup':'menu',
                'aria-expanded':'true' if 自身.菜单=='filter' else 'false',
            })

    def 排序按钮(自身,排序名:str)->object:
        '排序菜单钮'
        return 按钮(子节点=f'排序：{排序名}',变体='ghost',尺寸='sm',
            按下=自身.点击_排序按钮,
            额外属性={
                'aria-haspopup':'menu',
                'aria-expanded':'true' if 自身.菜单=='sort' else 'false',
            })

    def 点击_市场按钮(自身,事件:object=None):
        '打开或关上索引菜单'
        自身.切菜单('market')

    def 点击_标签按钮(自身,事件:object=None):
        '打开或关上标签菜单'
        自身.切菜单('filter')

    def 点击_排序按钮(自身,事件:object=None):
        '打开或关上排序菜单'
        自身.切菜单('sort')

    def 切菜单(自身,菜单名:str):
        '同时只开一个菜单'
        自身.菜单=None if 自身.菜单==菜单名 else 菜单名
        自身.刷新()

    def 关菜单(自身,事件:object=None):
        '选中或要求关上时收起'
        if 自身.菜单 is None:
            return
        自身.菜单=None
        自身.刷新()

    def 声明(自身,列表:dict|None)->声明组:
        '分类、标签和排序键按标题排列'
        值=None if 列表 is None else 列表.get('value')
        元=(值 or {}).get('metadata') or {}
        return 声明组(
            分类=显示声明(元.get('categories') or {}),
            标签=显示声明(元.get('labels') or {}),
            排序键=显示声明(元.get('sortKeys') or {}),
        )

    def 排序材料(自身,列表:dict)->tuple:
        '排序项、当前排序名与是否有方向'
        查询=列表.get('query') or {}
        排序项=[]
        if (查询.get('text') or '').strip()!='':
            排序项.append({'id':'relevance','label':'最佳匹配'})
        排序项.append({'id':'index','label':'默认顺序'})
        排序项.append({'id':'published','label':'发布时间'})
        for 项 in 自身.声明(列表).排序键:
            排序项.append({'id':'key:'+项.标识,'label':项.标题})
        排序=查询.get('sort') or {'kind':'index'}
        标识=排序菜单标识(排序)
        排序名='默认顺序'
        for 项 in 排序项:
            if 项['id']==标识:
                排序名=项['label']
        return 排序项,排序名,排序.get('kind') in ('published','key')

    def 菜单声明(自身,状态:dict,列表:dict)->tuple:
        '开着的那一张菜单。收着时没有这一项子组件'
        # 市场菜单带上管理索引
        if 自身.菜单=='market':
            条目=[{'id':索引['url'],'label':索引标签(索引)} for 索引 in 状态.get('indexes') or []]
            return (('市场菜单',菜单,{
                'open':True,
                'items':条目,
                'footer':[{'id':'manage','label':'管理索引源…'}],
                'selectedId':列表.get('url'),
                'onSelect':自身.选市场,
                'onClose':自身.关菜单,
                'anchor':自身.市场按钮(状态,列表),
            }),)
        # 标签菜单按已经选中的标签
        if 自身.菜单=='filter':
            已选=list((列表.get('query') or {}).get('labels') or [])
            条目=[{'id':项.标识,'label':项.标题} for 项 in 自身.声明(列表).标签]
            return (('标签菜单',菜单,{
                'open':True,
                'items':条目,
                'selectedIds':已选,
                'onSelect':自身.选标签,
                'onClose':自身.关菜单,
                'anchor':自身.标签按钮(已选),
                'align':'end',
            }),)
        # 排序菜单在有方向时加上升降序
        if 自身.菜单=='sort':
            排序项,排序名,有方向=自身.排序材料(列表)
            查询=列表.get('query') or {}
            份额={
                'open':True,
                'items':排序项,
                'selectedId':排序菜单标识(查询.get('sort') or {}),
                'onSelect':自身.选排序,
                'onClose':自身.关菜单,
                'anchor':自身.排序按钮(排序名),
                'align':'end',
            }
            if 有方向:
                排序=查询.get('sort') or {}
                方向文='改为降序' if 排序.get('direction')=='asc' else '改为升序'
                份额['footer']=[{'id':'direction','label':方向文}]
            return (('排序菜单',菜单,份额),)
        return ()

    def 选市场(自身,标识:object):
        '管理或切换索引'
        自身.菜单=None
        面=自身.属性
        if 标识=='manage':
            if 面.get('toggleSources') is not None:
                面['toggleSources']()
        elif 面.get('select') is not None:
            面['select'](标识)
        自身.刷新()

    def 选标签(自身,标识:object):
        '点一下加上，再点去掉'
        列表=自身.当前列表() or {}
        已选=list((列表.get('query') or {}).get('labels') or [])
        下一=[]
        见过=False
        for 项 in 已选:
            if 项==标识:
                见过=True
            else:
                下一.append(项)
        if 见过 is not True:
            下一.append(标识)
        查询下一=dict(列表.get('query') or {})
        查询下一['labels']=下一
        自身.菜单=None
        自身.提交查询(查询下一)

    def 提交查询(自身,查询:dict):
        '把查询交给控制器'
        面=自身.属性
        if 面.get('search') is not None:
            面['search'](查询)
        自身.刷新()

    def 选排序(自身,标识:str):
        '写成下一次查询的排序'
        列表=自身.当前列表() or {}
        查询=dict(列表.get('query') or {})
        排序=dict(查询.get('sort') or {})
        自身.菜单=None
        if 标识=='direction':
            if 排序.get('kind') not in ('published','key'):
                return
            排序['direction']='desc' if 排序.get('direction')=='asc' else 'asc'
        elif 标识 in ('index','relevance'):
            排序={'kind':标识}
        elif 标识=='published':
            排序={'kind':'published','direction':'desc'}
        elif 标识.startswith('key:'):
            元标识=标识[4:]
            键表=((列表.get('value') or {}).get('metadata') or {}).get('sortKeys') or {}
            键声明=键表.get(元标识)
            if not isinstance(键声明,dict):
                return
            排序={'kind':'key','id':元标识,'direction':键声明.get('order')}
        else:
            return
        查询['sort']=排序
        自身.提交查询(查询)

    def 分类行(自身,查询:dict,声明:声明组)->object:
        '全部在前，其余按声明顺序'
        # 全部在最前
        行子=[]

        def 选全部(事件:object=None):
            '清掉分类'
            查询下一=dict(查询)
            查询下一['category']=None
            自身.提交查询(查询下一)

        全部选中=查询.get('category') is None
        行子.append(胶囊标记(
            '全部',
            选中=全部选中,点击回调=选全部,
            额外属性={'aria-pressed':'true' if 全部选中 else 'false','data-dsh-css':样式模块},
        ))
        # 其余分类按声明顺序
        for 项 in 声明.分类:
            标识=项.标识

            def 选类(事件:object=None,标识:object=标识):
                '换成这个分类'
                查询下一=dict(查询)
                查询下一['category']=标识
                自身.提交查询(查询下一)

            该类选中=查询.get('category')==标识
            行子.append(胶囊标记(
                项.标题,
                选中=该类选中,点击回调=选类,
                额外属性={'aria-pressed':'true' if 该类选中 else 'false','data-dsh-css':样式模块},
            ))
        return div({
            'class':'categories',
            'data-dsh-css':样式模块,
            'role':'group',
            'aria-label':'分类',
        },*行子)

    def 改文本(自身,文字:str):
        '停输入后再把查询交给控制器。停下来的那一次会重铺，输入框换新，值与这一次相同'
        自身.文本=文字
        if 自身.文本定时 is not None:
            自身.文本定时.cancel()
        属性=自身.属性

        def 到点():
            '把当前字写进查询'
            状态=读状态(属性)
            列表=None if not isinstance(状态,dict) else 状态.get('listing')
            if 列表 is None or 属性.get('search') is None:
                return
            属性['search'](带文本(列表.get('query') or {},自身.文本))

        自身.文本定时=threading.Timer(文本延迟秒,到点)
        自身.文本定时.daemon=True
        自身.文本定时.start()
