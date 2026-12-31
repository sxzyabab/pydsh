'图片预览：说明与画面。字节经资源地址直接给 img，不再转对象地址'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import div,img,p
lazy from ....工具.工作区路径 import 工作区路径工具
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from ..服务.远程过程调用 import 宿主文件
lazy from .视口 import 缩放视口,缩放表面类名
lazy from .存储 import 默认缩放,缩放存储变了
lazy from ..图像.样式_图像体 import 样式模块,所有样式

__all__=['图像体','已载图片','图像媒体类型','样式模块','所有样式']

图像媒体={
    'png':'image/png',
    'jpg':'image/jpeg',
    'jpeg':'image/jpeg',
    'gif':'image/gif',
    'webp':'image/webp',
    'bmp':'image/bmp',
    'ico':'image/x-icon',
    'svg':'image/svg+xml',
}


def 图像媒体类型(路径:str)->str|None:
    '按文件名后缀取媒体类型。没登记的后缀没有'
    规范=路径.replace('\\','/')
    名=规范[规范.rfind('/')+1:].lower()
    扩展=名[名.rfind('.')+1:]
    return 图像媒体[扩展] if 扩展 in 图像媒体 else None


def 值文(百分比:object)->str:
    '缩放百分比文字'
    return f'{百分比}%'


class 已载图片(组件):
    '已载图片的画面。图片按容器铺满，固有宽度不再量'
    __样式表__=所有样式

    def 子组件(自身)->tuple:
        '缩放视口占一坑'
        return (('视口',缩放视口,{
            'preference':自身.属性.get('preference'),
            'labels':自身.属性.get('labels'),
            'onPreference':自身.属性.get('onPreference'),
            'children':div({
                'class':'surface '+缩放表面类名,
                'data-dsh-css':样式模块,
                'data-document-zoom-surface':'',
            },img({
                'class':'image',
                'data-dsh-css':样式模块,
                'decoding':'async',
                'draggable':'false',
                'referrerpolicy':'no-referrer',
                'src':自身.属性['url'],
                'alt':f'图片预览：{自身.属性["name"]}',
            })),
        }),)

    def 渲染(自身)->object:
        '缩放视口的坑，外层不占布局'
        return div({'style':'display:contents'},自身.取坑('视口'))


class 图像体(组件):
    '完整图片字节。比例由缩放控件给，适应宽度只把比例归到一倍'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,缩放存储变了)#页签或缩放偏好变了就重算

    def 取偏好(自身,签:dict)->object:
        '这一标签的缩放。没有则适应宽度'
        if '存储' not in 自身.属性:
            return 默认缩放
        快照=自身.属性['存储'].读快照()
        return 快照.按签.get(签['id'],默认缩放)

    def 计算标签(自身)->dict:
        '缩放控件用的文案'
        return {
            'controls':'缩放控件',
            'menu':'选择缩放比例',
            'out':'缩小',
            'into':'放大',
            'fitWidth':'适应宽度',
            'value':值文,
        }

    def 绑定改偏好(自身,签:dict)->可调用:
        '把这一签的写入收成回调'

        def 改偏好(值:object):
            自身.属性['存储'].缩放(签['id'],值)

        return 改偏好

    def 渲染(自身)->object:
        '说明或画面。一次只画一种'
        属性=自身.属性
        内容=属性['content']
        信息=属性['页签'].读()
        签=信息['tab']
        if 'retainTab' in 属性:
            属性['retainTab'](签['id'])
        路径=宿主文件(属性['resourceAddress'])['path']
        媒体=图像媒体类型(路径)
        数据=内容['data'] if 内容['kind']=='bytes' else None
        if 数据 is None or 媒体 is None:
            return p({'class':'status','data-dsh-css':样式模块,'role':'alert'},
                '图片预览需要完整文件内容')
        名=工作区路径工具.路径展示拆分(路径)['name']
        return div({'class':'frame','data-dsh-css':样式模块,'data-image-preview':''},
            已载图片({
                'url':属性['resourceAddress'],
                'name':名,
                'preference':自身.取偏好(签),
                'onPreference':自身.绑定改偏好(签),
                'labels':自身.计算标签(),
            }),
        )
