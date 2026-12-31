'Office 拥有源加载、转换失败与缺字体提示，环绕共享 PDF 视图'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div
lazy from ...ui_基础界面组件 import 文件类型字形
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from .存储 import 办公存储变了
lazy from ..服务.远程过程调用 import 宿主文件
lazy from ..面板.加载指示器 import 加载描述
lazy from .字体提示 import 字体提示,字体提示条
lazy from .样式_办公正文 import 样式模块,所有样式

__all__=['Office正文','办公正文','新建办公正文','样式模块','所有样式']


def _键齐(属性:dict)->bool:
    '页签、存储、内容、保留和 PDF 子槽都在才画'
    for 键 in ('页签','存储','content','resourceAddress','retainTab','load','renderSlot'):
        if 键 not in 属性:
            return False
    return True


def Office正文(属性:dict)->dict|None:
    '加载一次 Office 修订并保留至标签关闭。属性为合成 props'
    标签信息=属性['页签'].读()
    标签=标签信息['tab']
    保留标签=属性['retainTab']
    资源地址=属性['resourceAddress']
    内容=属性['content']
    请求=内容 if 内容.get('kind')=='renderer' else None
    if 请求 is None:
        return None
    修订=请求.get('revision')
    持有=属性['存储'].读快照().按签.get(标签['id'])
    视图=持有 if 持有 is not None and 持有.get('revision')==修订 else None
    保留标签(标签['id'])
    if 视图 is not None and 视图.get('failure') is not None:
        return {'kind':'office-failed','code':视图['failure']['code'],'message':视图['failure']['message'],'retry':'重试'}
    if 视图 is None or 'file' not in 视图:
        return {'kind':'office-loading','label':'文档渲染中...'}
    文件=视图['file']
    return {
        'kind':'office-body',
        'revision':修订,
        'version':文件.get('version'),
        'fontNotice':字体提示({'resourceAddress':资源地址,'sourceVersion':文件.get('version'),'fonts':文件.get('missingFonts',[])}),
        'pdf':{'kind':'bytes','data':文件.get('data')},
    }


def 新建办公正文(属性:dict)->object:
    '调用点入口：只按属性交回组件实例'
    return 办公正文(属性)


class 办公正文(组件):
    'Office 转换中的加载、失败重试与 PDF 结果'
    __样式表__=所有样式
    必需份额=('页签','存储')
    __监听事件__=(页签变了,办公存储变了)#页签或 Office 转换状态变了就重算

    def __init__(自身,属性:dict):
        '只记加载过的修订'
        super().__init__(属性)
        自身.已加载=None

    def _确保加载(自身):
        '修订尚未结算时请 Host 转一次，同一修订不重复发起'
        属性=自身.属性
        内容=属性['content']
        if 内容.get('kind')!='renderer':
            return
        标签=属性['页签'].读()['tab']
        修订=内容.get('revision')
        键=(标签.get('id'),修订)
        if 自身.已加载==键:
            return
        持有=属性['存储'].读快照().按签.get(标签['id'])
        if 持有 is not None and 持有.get('revision')==修订 and ('file' in 持有 or 持有.get('failure') is not None):
            自身.已加载=键
            return
        自身.已加载=键
        属性['load'](标签['id'],修订,宿主文件(属性['resourceAddress']),None,内容['loaded'],内容['failed'])

    def 子组件(自身)->tuple:
        '缺字体提示条占一坑。没有缺字体时不建'
        提示=Office正文(自身.属性)
        if 提示 is None or 提示['kind']!='office-body':
            return ()
        条=提示.get('fontNotice')
        if 条 is None:
            return ()
        return (('字体',字体提示条,{
            'fonts':条['fonts'],
            'sourceVersion':条.get('sourceVersion'),
        }),)

    def 绑定重载(自身)->可调用:
        '转换失败后重来一次'
        内容=自身.属性['content']
        重载=内容.get('reload')

        def 点(事件:object=None):
            '再转一次'
            if 重载 is not None:
                重载()

        return 点

    def 渲染(自身)->object:
        '加载、失败和 PDF 三种形态'
        #份额不齐只留空壳；齐了就先保证这一修订已经发起转换
        if not _键齐(自身.属性):
            return div({'style':'display:contents'})
        自身._确保加载()
        模型=Office正文(自身.属性)
        if 模型 is None:
            return div({'class':'body','data-dsh-css':样式模块})

        #还在转，或已经失败；失败时有重试回调才放按钮
        种类=模型['kind']
        if 种类=='office-loading':
            return div({
                'class':'body',
                'data-dsh-css':样式模块,
            },加载描述(模型['label']))
        if 种类=='office-failed':
            地址=自身.属性['resourceAddress']
            子=[文件类型字形(路径=地址,尺寸=36),div({},模型['message'])]
            重载=自身.属性['content'].get('reload')
            if 重载 is not None:
                子.append(button({'type':'button','被点击时':自身.绑定重载()},模型['retry']))
            return div({'class':'empty','data-dsh-css':样式模块},*子)

        #转完的 PDF 字节交给 Office 自己的子槽，字体提示另占一坑
        数据=模型['pdf']['data']
        if isinstance(数据,bytearray):
            数据=bytes(数据)
        槽=自身.属性['renderSlot']('sidebar.right.tab.document.office.pdf',{
            'resourceAddress':自身.属性['resourceAddress'],
            'content':{'kind':'bytes','data':数据},
            'wrap':自身.属性.get('wrap'),
            'addResource':自身.属性.get('addResource'),
            'setResources':自身.属性.get('setResources'),
            '页签':自身.属性['页签'],
        },{
            'entryKey':'@deepseek-ai/dsh-client-ui-sidebar-documentpreview/office',
        })
        子=[自身.取坑('字体')]
        if 槽 is not None:
            子.append(槽)
        return div({'class':'body','data-dsh-css':样式模块},*子)
