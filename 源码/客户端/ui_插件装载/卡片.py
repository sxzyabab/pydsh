'列表里的两张卡片：组合包卡片与官方插件卡片'
from pywebbridge.元素 import li,span
from ..ui_基础界面组件 import 插件画稿默认
from .常量 import 卡片画稿尺寸,条目画稿类,样式模块
from .骨架 import 启用开关,包状态标签列,卡片头
from .呈现 import 包展示信息,包状态
from .画稿与预览 import 包画稿,元数据错误

__all__=['包卡片','条目卡片']


class 包卡片(li):
    '一张打开详情的组合包卡片'

    def __init__(自身,属性):
        '名称、说明、标签和开关都在这一棵描述里，一次建成'
        # 属性带上包名和状态，高亮时加标记
        包=属性['pkg']
        文=包展示信息(包,属性['resolveText'])
        状态=包状态(包)
        额外={
            'class':'card cardLink',
            'data-dsh-css':样式模块,
            'data-plugin-package':包['name'],
            'data-plugin-status':状态,
            'data-plugin-card':'',
        }
        if 属性.get('highlighted') is True:
            额外['data-plugin-highlight']=''
        # 头里放图标、标签和启用开关
        标签列=包状态标签列(包,文,状态)
        头=卡片头({
            'title':文['title'],
            'onOpen':属性.get('onOpen'),
            'icon':包画稿({
                'src':None if 包.get('meta') is None else 包['meta'].get('icon'),
                '失败源':属性.get('失败源'),
                '记失败':属性.get('记失败'),
            }),
            'tags':标签列,
            'description':文.get('description'),
            'end':启用开关({
                'pkg':包,'title':文['title'],
                'busy':属性.get('busy'),'onSetEnabled':属性.get('onSetEnabled'),
            }),
        })
        # 元数据出错再挂错误块
        子=[头]
        错=None if 包.get('meta') is None else 包['meta'].get('error')
        if 错 is not None:
            子.append(元数据错误(错))
        super().__init__(额外,*子)


class 条目卡片(li):
    '一张打开官方插件页的卡片'

    def __init__(自身,属性):
        '标题来自登记，一行说明来自 summary 槽'
        条目=属性['item']
        类=条目画稿类.get(条目.标识,插件画稿默认)
        头=卡片头({
            'title':条目.标签,
            'onOpen':属性.get('onOpen'),
            'icon':类(卡片画稿尺寸),
            'description':属性['renderSlot']('plugins.item',{'view':'summary'},{'only':条目.标识}),
        })
        super().__init__({
            'class':'card cardLink',
            'data-dsh-css':样式模块,
            'data-plugin-item':条目.标识,
        },头)
