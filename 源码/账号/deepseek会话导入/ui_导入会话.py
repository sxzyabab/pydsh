'侧栏导入按钮和对话框。页面由 pywebbridge 画，文件字节直接交给宿主服务'
from threading import Event as 事件门闩,Thread as 线程
from pywebbridge.js import JavaScript对象
from pywebbridge.元素 import button,div,input,label,option,p,progress,select,span
from pywebbridge.元素.SVG import svg
from ...客户端.ui_基础界面组件 import path
from ...客户端.ui_基础界面组件 import 组件
from ...客户端.ui_基础界面组件 import 模态,模态样式表
from ...工具.线程调度 import 排微任务#线程跑完的回页刷新走进程内定时堆
from .异常 import 导出来源错误,导入已停止
from .文件读取 import 读出字节,文件字节数,文件大小文本
from .样式_导入会话 import 样式模块,所有样式 as 导入样式

__all__=['导入会话动作','样式模块']

def 带样式(类名=None,额外=None):
    '这一页的样式模块属性'
    属性={'data-dsh-css':样式模块}
    if isinstance(类名,str) and 类名!='':
        属性['class']=类名
    if 额外 is not None:
        属性.update(额外)
    return 属性

def 当前工作区(注册表,会话存储):
    '在线会话所在的工作区。对不上就没有默认值'
    在线=set()
    for 会话 in 会话存储.列出():
        在线.add(会话.id)
    for 工作区 in 注册表.列出():
        for 标识 in 工作区.会话标识列:
            if 标识 in 在线:
                return 工作区.id
    return None

class 导入会话动作(组件):
    '新建会话旁边的导入入口。对话框交给共享模态'
    __样式表__=(*导入样式,*模态样式表)

    def __init__(自身,属性):
        '只记导入状态，节点全部由描述生成'
        super().__init__(属性)
        自身.开=False
        自身.阶段='editing'
        自身.错误=None
        自身.文件=None
        自身.文件名=None
        自身.文件大小=None
        自身.工作区标识=None
        自身.进度=None
        自身.结果=None
        自身.工作区名=''
        自身.占位=None
        自身.停止=事件门闩()

    def 渲染(自身):
        '入口按钮与槽位原有内容并排，对话框由渲染器安放'
        子列=[]
        子=自身.属性.get('children')
        if 子 is not None and (type(子) is JavaScript对象 or hasattr(子,'nodeType')):
            子列.append(子)
        类名='trigger wide' if 自身.属性.get('wide') is True else 'trigger'
        子列.append(button(
            带样式(类名,{
                'type':'button',
                'aria-label':'导入 DeepSeek 会话',
                'title':'导入 DeepSeek 会话',
                '被点击时':自身.点击_打开按钮,
            }),
            svg({
                'xmlns':'http://www.w3.org/2000/svg',
                'width':'18',
                'height':'18',
                'viewBox':'0 0 24 24',
                'fill':'none',
                'aria-hidden':'true',
            },path({
                'd':'M12 16V4M7 9l5-5 5 5M5 20h14',
                'stroke':'currentColor',
                'stroke-width':'1.6',
                'stroke-linecap':'round',
                'stroke-linejoin':'round',
            })),
        ))
        坑=自身.取坑('对话框')
        if 坑 is not None:
            子列.append(坑)
        return div({'style':'display:contents'},*子列)

    def 子组件(自身):
        '对话框。开着才由模态画出'
        if 自身.开 is not True:
            return ()
        return (('对话框',模态,自身.对话框份额()),)

    def 对话框份额(自身):
        '这一轮模态的份额'
        完成=自身.阶段=='done'
        if 完成:
            正文=(自身.结果区(),)
            页脚=(button(带样式('fileButton',{'type':'button','被点击时':自身.点击_关闭按钮}),'完成'),)
        else:
            正文=[
                p(带样式(None),'选择从 DeepSeek 官网导出的 ZIP 文件（deepseek_data-*.zip），以及接收这些会话的工作区。'),
                自身.字段区(),
            ]
            if 自身.阶段=='running':
                正文.append(自身.进度条())
            if 自身.阶段=='editing' and 自身.错误 is not None:
                正文.append(div(带样式('error'),自身.错误))
            页脚=自身.按钮区()
        return {
            'open':True,
            'title':'导入 DeepSeek 会话记录',
            'closeLabel':'关闭',
            'children':正文,
            'footer':页脚,
            'onClose':自身.点击_关闭按钮,
        }

    def 点击_打开按钮(自身,事件=None):
        '打开对话框，并尽量选中当前会话的工作区'
        注册表=自身.属性.get('工作区注册表')
        会话存储=自身.属性.get('会话存储')
        if 自身.工作区标识 is None and 注册表 is not None and 会话存储 is not None:
            自身.工作区标识=当前工作区(注册表,会话存储)
        自身.开=True
        自身.阶段='editing'
        自身.错误=None
        自身.刷新()

    def 点击_关闭按钮(自身,事件=None):
        '关掉并停掉这一次导入'
        自身.停止.set()
        if 自身.占位 is not None:
            自身.占位.停止.set()
        自身.开=False
        自身.阶段='editing'
        自身.刷新()

    def 字段区(自身):
        '文件和工作区两行'
        return div(带样式('fields'),自身.文件行(),自身.工作区行())

    def 文件行(自身):
        '选择一个 zip。标签点击_打开按钮 native 文件框，选中的 File 留在实例上'
        值子=[]
        if 自身.文件 is not None:
            值子.append(span(带样式('fileName'),自身.文件名))
            if 自身.文件大小 is not None:
                值子.append(span(带样式('fileSize'),文件大小文本(自身.文件大小)))
        跑着=自身.阶段=='running'
        钮文='选择文件…' if 自身.文件 is None else '重新选择'
        框属性={
            'type':'file',
            'accept':'.zip,application/zip',
            'aria-label':'导出文件',
            'tabindex':'-1',
            '已变更时':自身.选了,
        }
        if 跑着:
            框属性['disabled']=True
        值子.append(label(
            带样式('fileButton'),
            span({},钮文),
            input(带样式('hiddenInput',框属性)),
        ))
        return div(
            带样式('field'),
            span(带样式('label'),'导出文件'),
            div(带样式('value'),*值子),
        )
    def 选了(自身,事件=None):
        '收下第一个文件，并允许同一份再选一次'
        目标=getattr(事件,'target',None) if 事件 is not None else None
        列表=getattr(目标,'files',None) if 目标 is not None else None
        选中=None
        if 列表 is not None and len(列表)>0:
            选中=列表[0]
        if 目标 is not None:
            目标.value=''
        if 选中 is None:
            return
        自身.文件=选中
        自身.文件名=getattr(选中,'name',None) or ''
        自身.文件大小=文件字节数(选中)
        自身.阶段='editing'
        自身.错误=None
        自身.刷新()

    def 工作区行(自身):
        '从注册表列出工作区'
        工作区项=[]
        注册表=自身.属性.get('工作区注册表')
        if 注册表 is not None:
            for 工作区 in 注册表.列出():
                工作区项.append((工作区.id,工作区.标题))
        选项=[option({'value':''},'选择工作区')]
        for 标识,标题 in 工作区项:
            项属性={'value':str(标识)}
            if 标识==自身.工作区标识:
                项属性['selected']=True
            选项.append(option(项属性,标题))
        框属性={'已变更时':自身.换了工作区}
        if 自身.阶段=='running':
            框属性['disabled']=True
        return div(
            带样式('field'),
            span(带样式('label'),'工作区'),
            div(带样式('value'),select(带样式('workspaceButton',框属性),*选项)),
        )

    def 换了工作区(自身,事件=None):
        '记住选中的工作区'
        目标=getattr(事件,'target',None) if 事件 is not None else None
        标识=getattr(目标,'value',None) if 目标 is not None else None
        自身.工作区标识=标识 if isinstance(标识,str) and 标识!='' else None
        自身.阶段='editing'
        自身.错误=None
        自身.刷新()

    def 按钮区(自身):
        '取消和导入'
        取消=button(带样式('fileButton',{'type':'button','被点击时':自身.点击_关闭按钮}),'取消')
        禁用=自身.阶段=='running' or 自身.文件 is None or 自身.工作区标识 is None
        导入属性=带样式('fileButton',{'type':'button'})
        导入属性['disabled']=禁用
        if not 禁用:
            导入属性['被点击时']=自身.点击_导入按钮
        return (取消,button(导入属性,自身.导入按钮文()))

    def 导入按钮文(自身):
        '进行中显示进度，否则显示导入'
        if 自身.阶段!='running' or 自身.进度 is None:
            return '导入'
        if 自身.进度['phase']=='reading':
            return '正在导入…'
        return f'正在导入 {自身.进度["done"]}/{自身.进度["total"]}'

    def 进度条(自身):
        '读文件时不定进度，写入时按已完成的会话数'
        条属性=带样式('progress',{'aria-label':自身.导入按钮文()})
        if 自身.进度 is not None and 自身.进度['phase']=='importing':
            条属性['max']=自身.进度['total'] if 自身.进度['total']>0 else 1
            条属性['value']=自身.进度['done']
        return progress(条属性)

    def 结果区(自身):
        '导入完成后的三句摘要'
        结果=自身.结果
        数量=len(结果['sessionIds'])
        段=[p({},f'已导入 {数量} 个会话到工作区 {自身.工作区名}。')]
        if 结果['omittedByLimit']>0:
            省略=结果['omittedByLimit']
            段.append(p({},f'{省略} 个较早的会话超出导入上限，未导入。'))
        if len(结果['skipped'])>0:
            跳过=len(结果['skipped'])
            段.append(p({},f'{跳过} 个会话无法导入。'))
        return div(带样式('summary'),*段)

    def 回页面(自身,动作):
        '回页刷新走零延时微任务：工作线程不直接改组件，状态改动排到 D3 上再跑'
        排微任务(动作)

    def 点击_导入按钮(自身,事件=None):
        '在线程里读文件并导入，页面线程只改对话框'
        服务=自身.属性.get('导入服务')
        注册表=自身.属性.get('工作区注册表')
        if 服务 is None or 注册表 is None or 自身.文件 is None or 自身.工作区标识 is None:
            return
        工作区=注册表.获取(自身.工作区标识)
        if 工作区 is None:
            自身.错误='所选工作区已不存在，请重新选择。'
            自身.刷新()
            return
        自身.工作区名=工作区.标题
        自身.停止=事件门闩()
        自身.占位=None
        自身.阶段='running'
        自身.进度={'phase':'reading'}
        自身.错误=None
        自身.刷新()
        文件=自身.文件
        停止=自身.停止

        def 跑():
            '读字节、占槽、写入。结束时回到页面'
            try:
                自身.跑导入(服务,工作区,文件,停止)
            except 导入已停止:
                return
            except Exception as 错误:
                消息=str(错误)

                def 失败画():
                    '回到编辑并显示这次失败'
                    if 停止.is_set():
                        return
                    自身.阶段='editing'
                    自身.错误=f'导入失败：{消息}'
                    自身.刷新()

                自身.回页面(失败画)

        线程(target=跑,daemon=True).start()

    def 跑导入(自身,服务,工作区,文件,停止):
        '先查上限和大小，再占槽写入'
        #超过上限直接失败；占到槽之后才写入，结束回到页面
        限额=服务.限额()
        上限=限额['maxUploadBytes']
        大小=文件字节数(文件)
        if 大小 is not None and 大小>上限:
            自身.报失败(停止,'too-large',f'文件过大：最多 {文件大小文本(上限)}。')
            return
        if 停止.is_set():
            raise 导入已停止()
        try:
            字节=读出字节(文件)
        except 导出来源错误 as 错误:
            自身.报失败(停止,错误.原因,失败说明(错误.原因,str(错误)))
            return
        if len(字节)>上限:
            自身.报失败(停止,'too-large',f'文件过大：最多 {文件大小文本(上限)}。')
            return
        占位=服务.认领()
        if 占位 is None:
            自身.报失败(停止,'busy','已有一个导入正在进行，请稍后再试。')
            return
        自身.占位=占位
        try:
            if 停止.is_set():
                占位.停止.set()
                raise 导入已停止()

            def 进度(已完成,总数):
                '写入过程中的会话计数'
                def 画():
                    '把计数画进对话框'
                    if 停止.is_set():
                        return
                    自身.进度={'phase':'importing','done':已完成,'total':总数}
                    自身.阶段='running'
                    自身.刷新()

                自身.回页面(画)

            结果=服务.导入归档(字节,工作区,进度,占位)
        except 导入已停止:
            raise
        except 导出来源错误 as 错误:
            自身.报失败(停止,错误.原因,失败说明(错误.原因,str(错误)))
            return
        finally:
            服务.释放(占位)
            if 自身.占位 is 占位:
                自身.占位=None

        def 完成画():
            '显示摘要'
            if 停止.is_set():
                return
            自身.阶段='done'
            自身.结果=结果
            自身.刷新()

        自身.回页面(完成画)

    def 报失败(自身,停止,原因,消息):
        '回到编辑态并显示对应文案'
        def 画():
            '失败时对话框还开着才改'
            if 停止.is_set():
                return
            自身.阶段='editing'
            自身.错误=消息 if 原因=='too-large' or 原因=='unknown' else 失败说明(原因,消息)
            自身.刷新()

        自身.回页面(画)

    def 拆除(自身):
        '卸下时停掉还在写的那一次'
        自身.停止.set()
        if 自身.占位 is not None:
            自身.占位.停止.set()
        super().拆除()

def 失败说明(原因,消息):
    '整包失败用固定中文。不认识的类别带上宿主说明'
    if 原因=='unreadable-archive':
        return '该文件不是可读取的 ZIP 压缩包。'
    if 原因=='missing-manifest':
        return '这不是 DeepSeek 导出数据：缺少 manifest.json。'
    if 原因=='missing-index':
        return '这不是 DeepSeek 导出数据：缺少 chat_session_index.json，或该文件无法读取。'
    if 原因=='unsupported-version':
        return '不支持该导出格式版本。'
    if 原因=='no-conversations':
        return '导出数据中没有可导入的会话。'
    if 原因=='workspace-not-found':
        return '所选工作区已不存在，请重新选择。'
    if 原因=='busy':
        return '已有一个导入正在进行，请稍后再试。'
    if 原因=='too-large':
        return 消息
    return f'导入失败：{消息}'
