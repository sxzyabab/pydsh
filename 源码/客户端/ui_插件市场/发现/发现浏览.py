'发现页共用描述助手，以及列表骨架、空态、条目卡片与条目动作'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,img,li,p,span,ul,元素
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 按钮,只读标签
lazy from ...ui_基础界面组件 import 状态点标记
lazy from ...ui_基础界面组件 import 摆位规格
lazy from ...ui_基础界面组件 import 插件画稿默认
lazy from .呈现 import 可安装,格式日期,取中文文本,呈现版本,条目标题
lazy from .样式_发现区 import 样式模块

__all__=[
    '样式模块','文本延迟秒','图标边',
    '读状态','排序菜单标识','未筛选','市场图标','悬停说明','发现浏览部分',
]
文本延迟秒=0.25
图标边=36


def 读状态(属性:dict)->dict:
    '取整份发现状态'
    return 属性['发现存储'].读快照()


def 排序菜单标识(排序:dict)->object:
    '排序菜单里的标识'
    if 排序.get('kind')=='key':
        return 'key:'+str(排序.get('id'))
    return 排序.get('kind')


def 未筛选(查询:object)->bool:
    '没有字、分类和标签'
    if 查询 is None:
        return True
    return 查询.get('text','').strip()=='' and 查询.get('category') is None and len(查询.get('labels') or [])==0


class 市场图标(元素):
    '图标加载失败时用默认画稿。地址没变过才画 img'
    def __init__(自身,地址:object,尺寸:object,失败地址:object,出错时:可调用|None=None):
        自身.地址参数=地址
        自身.尺寸参数=尺寸
        自身.失败地址参数=失败地址
        自身.出错时参数=出错时
        super().__init__({})

    def 构建(自身)->object:
        地址=自身.地址参数
        尺寸=自身.尺寸参数
        if not isinstance(地址,str) or 地址=='' or 地址==自身.失败地址参数:
            return 插件画稿默认(尺寸)
        return img({
            'class':'image',
            'data-dsh-css':样式模块,
            'src':地址,
            'width':str(尺寸),
            'height':str(尺寸),
            'alt':'',
            'loading':'lazy',
            'referrerpolicy':'no-referrer',
            '出错时':自身.出错时参数,
        })


class 悬停说明(span):
    '贴在锚旁的说明。显隐交给样式表的 hover 规则，锚名由调用方一次算定'
    def __init__(自身,锚名:str,文本:str):
        super().__init__({
            'class':'tip',
            'data-dsh-css':样式模块,
            'role':'tooltip',
        },文本,样式=摆位规格(锚点侧='bottom',间隙=6,边距=12).定位样式(锚名))


class 发现浏览部分:
    '列表骨架、空态与失败行，以及条目卡片和唯一的动作'
    def 列表骨架(自身,标签文:str)->object:
        '四行卡片骨架'
        项列=[]
        序号=0
        while 序号<4:
            项列.append(li({
                'class':'card',
                'data-dsh-css':样式模块,
                'aria-hidden':'true',
            },
                span({'class':'icon skeletonFill','data-dsh-css':样式模块}),
                div({'class':'main','data-dsh-css':样式模块},
                    span({'class':'skeletonBar skeletonTitle skeletonFill','data-dsh-css':样式模块}),
                    span({'class':'skeletonBar skeletonDescription skeletonFill','data-dsh-css':样式模块}),
                ),
            ))
            序号=序号+1
        return ul({
            'class':'cards',
            'data-dsh-css':样式模块,
            'role':'status',
            'aria-label':标签文,
            'aria-busy':'true',
        },*项列)

    def 失败行(自身,文句:str,重试:可调用|None)->object:
        '一句失败和重试'
        return div({
            'class':'failure','data-dsh-css':样式模块,
        },
            p({
                'class':'error','data-dsh-css':样式模块,'role':'alert',
            },状态点标记(状态='error'),文句),
            按钮('重试',变体='outline',尺寸='sm',按下=重试),
        )

    def 空状态(自身,属性:dict)->object:
        '还没有索引源'
        return div({
            'class':'empty','data-dsh-css':样式模块,
        },
            插件画稿默认(48),
            p({'class':'emptyTitle','data-dsh-css':样式模块},'还没有插件索引'),
            p({'class':'muted','data-dsh-css':样式模块},'添加一个插件索引，即可在这里浏览和安装其中的插件'),
            按钮('添加索引源',变体='primary',尺寸='sm',图标=具名图标.加号16({'size':13}),
                按下=属性.get('toggleSources')),
        )

    def 条目卡片(自身,条目:dict,标签列:list)->object:
        '图标、标题、标签、一句说明，以及唯一的动作'
        名称=条目.get('name')
        标题=条目标题(条目)
        版本=呈现版本(条目)
        日期=格式日期(版本.get('publishTimestamp') or 0,'medium')

        def 失败了(事件:object=None,名称:object=名称,地址:object=条目.get('icon')):
            '记下失败的地址，下次用默认画稿'
            自身.图标失败[名称]=地址
            自身.刷新()

        def 打开(事件:object=None):
            '打开这个条目'
            自身.已打开=条目
            自身.刷新()

        # 标题打开条目，声明过的标签跟在后面
        题行子=[button({
            'type':'button',
            'class':'cardOpen',
            'data-dsh-css':样式模块,
            'aria-label':f'查看 {标题}',
            '被点击时':打开,
        },标题)]
        已声明=(条目.get('metadata') or {}).get('labels') or []
        for 标签项 in 标签列:
            if 标签项.标识 in 已声明:
                题行子.append(只读标签(子=标签项.标题))
        # 说明、版本和作者，动作放在行尾
        主子=[div({'class':'titleRow','data-dsh-css':样式模块},*题行子)]
        说明=None if 条目.get('description') is None else 取中文文本(条目['description'])
        if 说明 is not None:
            主子.append(span({
                'class':'description','data-dsh-css':样式模块,
            },说明))
        版本出='' if 版本.get('version') is None else str(版本.get('version'))
        if 条目.get('author') is None:
            元文=f'{版本出} · {日期}'
        else:
            元文=f'{版本出} · {条目.get("author")} · {日期}'
        主子.append(span({'class':'meta','data-dsh-css':样式模块},元文))
        动作=自身.条目动作(条目,标题)
        return li({
            'class':'card',
            'data-dsh-css':样式模块,
            'data-market-entry':名称 or '',
        },
            span({'class':'icon','data-dsh-css':样式模块,'aria-hidden':'true'},
                市场图标(条目.get('icon'),图标边,自身.图标失败.get(名称),失败了)),
            div({'class':'main','data-dsh-css':样式模块},*主子),
            div({'class':'cardEnd','data-dsh-css':样式模块},*动作),
        )

    def 条目动作(自身,条目:dict,标题:str)->list:
        '未安装且可装则安装。否则打开已安装'
        安装态=(条目.get('installation') or {}).get('status')
        if 安装态!='not-installed':
            态文='已安装'
            if 安装态=='update-available':
                态文='有新版本'
            elif 安装态=='provided':
                态文='随 DSH 提供'

            def 打开已装(事件:object=None):
                '切到已安装并打开这个包'
                if 自身.属性.get('openPackage') is not None:
                    自身.属性['openPackage'](条目.get('name'))

            return [按钮(态文,变体='ghost',尺寸='sm',按下=打开已装,
                无障碍名=f'在已安装中查看 {标题}')]
        版本=呈现版本(条目)
        兼容=版本.get('compatibility') or {}
        if 可安装(兼容) is not True:
            运行时=兼容.get('runtimeVersion')
            锚名='--dsh-market-blocked-'+str(id(条目))#同一轮同一个条目写同一个锚名
            return [span({'class':'tipHost','data-dsh-css':样式模块},
                按钮('安装',变体='outline',尺寸='sm',禁用=True,无障碍名=f'安装 {标题}'),
                悬停说明(锚名,'没有与当前 DSH '+('' if 运行时 is None else str(运行时))+' 兼容的版本'),
                样式={'anchor-name':锚名},
            )]

        def 安装(事件:object=None):
            '打开确认，安装默认版本'
            自身.请求确认(条目,版本)

        return [按钮('安装',变体='outline',尺寸='sm',按下=安装,无障碍名=f'安装 {标题}')]
