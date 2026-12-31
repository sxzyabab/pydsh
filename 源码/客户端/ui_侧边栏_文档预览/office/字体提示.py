'缺字体提示与它的详情面板'
from __future__ import annotations
lazy from pywebbridge.元素 import button,div,span,text
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from .存储 import 办公存储变了

__all__=['字体提示','字体提示条','新建字体提示条','字体动作','新建字体动作']


def 字体提示(属性:dict)->dict|None:
    '展示缺字体；关闭仅对本源版本在本组件仍挂载期间生效'
    字体=属性.get('fonts')
    if 字体 is None or len(字体)==0:
        return None
    return {
        'kind':'font-notice',
        'message':f'缺少文档使用的字体：{", ".join(字体)}，可能影响文字和排版。',
        'title':'缺失的字体',
        'description':'本次预览无法使用以下字体，预览中的文字和排版可能与原文档不同。',
        'count':f'{len(字体)} 种字体',
        'fonts':list(字体),
        'showMore':'显示更多',
        'dismiss':'关闭字体提示',
        'closeDetails':'关闭字体详情',
    }


def 新建字体提示条(属性:dict)->object:
    '调用点入口：只按属性交回组件实例'
    return 字体提示条(属性)


def _动作键齐(属性:dict)->bool:
    '内容和页签、存储都在才画'
    return 'content' in 属性 and '页签' in 属性 and '存储' in 属性


def 新建字体动作(属性:dict)->object:
    '调用点入口：只按属性交回组件实例'
    return 字体动作(属性)


class 字体提示条(组件):
    '缺字体横幅与详情；关闭只在本组件仍挂载时生效'

    def __init__(自身,属性:dict):
        '只记关闭版本与详情开合'
        super().__init__(属性)
        自身.已关版本=None
        自身.详情开=False

    def 切换详情(自身,事件:object=None):
        '打开或收起字体名单'
        自身.详情开=not 自身.详情开
        自身.刷新()

    def 关闭(自身,事件:object=None):
        '只隐藏当前源版本'
        自身.已关版本=自身.属性.get('sourceVersion')
        自身.详情开=False
        自身.刷新()

    def 渲染(自身)->object:
        '横幅在前，详情在后。藏着的那一块保留节点只加 hidden'
        模型=字体提示(自身.属性)
        藏=模型 is None or 自身.已关版本==自身.属性.get('sourceVersion')
        if 模型 is None:
            横幅子=[span({}),
                button({'type':'button','被点击时':自身.切换详情}),
                button({'type':'button','被点击时':自身.关闭})]
            详情子=[div({}),button({'type':'button','被点击时':自身.切换详情})]
        else:
            横幅子=[
                span({},text(模型['message'])),
                button({'type':'button','被点击时':自身.切换详情},text(模型['showMore'])),
                button({'type':'button','被点击时':自身.关闭},text(模型['dismiss'])),
            ]
            行=[]
            for 文 in (模型['title'],模型['description'],模型['count'],*模型['fonts']):
                行.append(div({},text(文)))
            详情子=[
                div({},*行),
                button({'type':'button','被点击时':自身.切换详情},text(模型['closeDetails'])),
            ]
        return div({},
            div({'class':'font-notice','role':'status','hidden':True if 藏 else None},*横幅子),
            div({'class':'font-details','hidden':True if 藏 or not 自身.详情开 else None},*详情子),
        )


class 字体动作(组件):
    '工具条上只展示当前修订的缺字体'
    __监听事件__=(页签变了,办公存储变了)#页签或 Office 转换状态变了就重算
    必需份额=('页签','存储')

    def 持有文件(自身)->dict|None:
        '本标签这一修订的转换结果。对不上则 None'
        内容=自身.属性.get('content')
        取标签=自身.属性.get('页签')
        存储=自身.属性.get('存储')
        if 内容 is None or 内容.get('kind')!='renderer' or 取标签 is None or 存储 is None:
            return None
        信息=取标签.读()
        签=信息['tab']
        标签标识=签['id']
        持有=存储.读快照().按签.get(标签标识)
        if 持有 is None or 持有.get('revision')!=内容.get('revision') or 'file' not in 持有:
            return None
        return 持有['file']

    def 条材料(自身)->dict:
        '这一轮交给提示条的缺字体与源版本'
        文件=自身.持有文件()
        if 文件 is None:
            return {'fonts':[],'sourceVersion':None}
        return {'fonts':文件.get('missingFonts',[]),'sourceVersion':文件.get('version')}

    def 子组件(自身)->tuple:
        '提示条占一坑'
        return (('条',字体提示条,自身.条材料()),)

    def 渲染(自身)->object:
        '提示条的坑'
        return div({},自身.取坑('条'))
