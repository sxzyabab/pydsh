'通用设置里的 DeepSeek 会话导入行。页面由 pywebbridge 画，文件字节直接交给宿主服务'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from concurrent.futures import Future as 承诺结果,TimeoutError as 等待超时
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from threading import Event as 事件门闩
lazy from pywebbridge.元素 import (
    button,div,input,label,option,p,progress,select,span,
)
lazy from pywebbridge.js import new as 新建
lazy from ...客户端.ui_基础界面组件 import (
    按钮,组件,模态规格,模态样式表,模态样式模块,文本度量工具,
)
lazy from ...工具.线程调度 import 线程调度器#导入线程跑完的回页刷新走进程内定时堆
lazy from .导入 import 导入进度,阶段读取,阶段写入
lazy from .异常 import 导出来源错误,导入已停止,说明文本工具
lazy from .样式_导入会话 import 样式模块,所有样式 as 导入样式
if 仅类型检查:
    from .服务 import 导入服务,导入占位
    from .导入 import 导入结果
__all__=['导入会话行','样式模块']

读文件等待秒=600#整包上限 512MB，慢盘也要读完；设上限只为让导入线程不会永远挂着
界面阶段编辑='编辑'#选文件与工作区
界面阶段运行='运行'#正在读字节或写入会话
界面阶段完成='完成'#显示摘要


class 导入界面工具:
    '导入行的样式属性、失败说明与文件大小'

    @staticmethod
    def 取样式属性(类名:str|None=None,额外:dict|None=None)->dict:
        '这一行的样式模块属性'
        属性={'data-dsh-css':样式模块}
        if isinstance(类名,str) and 类名!='':
            属性['class']=类名
        if 额外 is not None:
            属性.update(额外)
        return 属性

    @staticmethod
    def 格式化失败说明(原因:str,消息:str)->str:
        '整包失败用固定中文。不认识的类别按导入失败带上宿主说明'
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

    @staticmethod
    def 读取文件字节数(文件:object)->int|None:
        '页面 File 上的 size。不是数字时没有结果；桥上的 number 可能是浮点，交回前收成整数'
        大小=getattr(文件,'size',None)
        if isinstance(大小,bool) or not isinstance(大小,(int,float)) or 大小<0:
            return None
        return int(大小)


def 读取文件字节(文件:object,窗口:object)->bytes:
    '页面 File 的整份字节。FileReader 的回调跑在页面线程上，导入线程在这里等它'
    文件读取器=新建(窗口.FileReader)
    结果=承诺结果()

    def 读完(_事件:object|None=None):
        '桥把 ArrayBuffer 按字节值过线，这里拿到的就是 bytes'
        结果.set_result(文件读取器.result)

    def 读失败(_事件:object|None=None):
        '读不出来只报固定句，页面给的错误文本可能带路径'
        结果.set_exception(导出来源错误('unreadable-archive','读不出所选导出文件的字节'))

    文件读取器.onload=读完
    文件读取器.onerror=读失败
    文件读取器.readAsArrayBuffer(文件)
    try:
        字节=结果.result(读文件等待秒)
    except 等待超时:
        raise 导出来源错误('unreadable-archive','读取所选导出文件超时') from None
    if not isinstance(字节,(bytes,bytearray)):
        raise 导出来源错误('unreadable-archive','读不出所选导出文件的字节')
    return bytes(字节)


class 导入会话行(组件):
    '通用设置数据管理区的一行，加它自己的导入对话框'
    __样式表__=(*导入样式,*模态样式表)
    必需份额=('导入服务','工作区注册表','会话存储')
    需要真节点=True#FileReader 只能从这一页的窗口取
    __监听事件__=()

    def __init__(自身,属性:dict):
        '只记导入状态，节点全部由描述生成'
        super().__init__(属性)
        自身.已打开=False
        自身.阶段=界面阶段编辑
        自身.错误=None
        自身.文件=None
        自身.文件名=''
        自身.文件大小=None
        自身.工作区标识=None
        自身.进度=None
        自身.结果=None
        自身.工作区名=''
        自身.占位=None
        自身.停止门闩=事件门闩()

    def 渲染(自身)->object:
        '设置里的一行；导入对话框开着时一并画出遮罩与对话框'
        界面节点列表=[自身.设置行()]
        if 自身.已打开 is True:
            界面节点列表.append(自身.对话框节点())
        return div(导入界面工具.取样式属性('shell'),*界面节点列表)

    def 设置行(自身)->object:
        '通用设置数据管理区的一行'
        return div(导入界面工具.取样式属性('row'),
            div({},
                div(导入界面工具.取样式属性('title'),'导入 DeepSeek 会话记录'),
                div(导入界面工具.取样式属性('description'),'把 DeepSeek 官网导出的 ZIP 导入所选工作区。'),
            ),
            button(
                导入界面工具.取样式属性(None,{'type':'button','被点击时':自身.点击_打开按钮}),
                '导入',
            ),
        )

    def 对话框节点(自身)->object:
        '对话框的遮罩与主体。正文和页脚都在这里生成描述'
        规格=模态规格.从份额({
            'open':True,
            'title':'导入 DeepSeek 会话记录',
            'closeLabel':'关闭',
            'children':自身.对话框正文(),
            'footer':自身.对话框页脚(),
        })
        return div(
            {'class':'root','data-dsh-css':模态样式模块},
            *规格.拼对话框(自身.点击_关闭按钮),
        )

    def 对话框正文(自身)->list:
        '编辑时是文件与工作区两行，运行时加进度条，完成时只交摘要'
        if 自身.阶段==界面阶段完成:
            return [自身.结果区()]
        正文=[
            p({},'选择从 DeepSeek 官网导出的 ZIP 文件（deepseek_data-*.zip），以及接收这些会话的工作区。'),
            自身.字段区(),
        ]
        if 自身.阶段==界面阶段运行:
            正文.append(自身.进度条())
        if 自身.阶段==界面阶段编辑 and 自身.错误 is not None:
            正文.append(div(导入界面工具.取样式属性('error'),自身.错误))
        return 正文

    def 对话框页脚(自身)->tuple:
        '完成时只有完成按钮，否则是取消与导入'
        if 自身.阶段==界面阶段完成:
            return (按钮(子节点='完成',变体='primary',按下=自身.点击_关闭按钮),)
        return 自身.按钮区()

    def 点击_打开按钮(自身,事件:object|None=None):
        '打开对话框，并尽量选中当前会话的工作区'
        if 自身.工作区标识 is None:
            自身.工作区标识=自身.当前工作区()
        自身.已打开=True
        自身.阶段=界面阶段编辑
        自身.错误=None
        自身.刷新()

    def 当前工作区(自身)->object|None:
        '在线会话所在的工作区。对不上就没有默认值'
        在线=set()
        for 会话 in 自身.属性['会话存储'].列出():
            在线.add(会话.id)
        for 工作区 in 自身.属性['工作区注册表'].列出():
            for 标识 in 工作区.会话标识列:
                if 标识 in 在线:
                    return 工作区.标识
        return None

    def 点击_关闭按钮(自身,事件:object|None=None):
        '关掉并停掉这一次导入'
        自身.停止门闩.set()
        if 自身.占位 is not None:
            自身.占位.停止门闩.set()
        自身.已打开=False
        自身.阶段=界面阶段编辑
        自身.刷新()

    def 字段区(自身)->object:
        '文件和工作区两行'
        return div(导入界面工具.取样式属性('fields'),自身.文件行(),自身.工作区行())

    def 文件行(自身)->object:
        '选择一个 zip。标签点开原生文件框，选中的 File 留在实例上'
        值节点列表=[]
        if 自身.文件 is not None:
            值节点列表.append(span(导入界面工具.取样式属性('fileName'),自身.文件名))
            if 自身.文件大小 is not None:
                值节点列表.append(span(
                    导入界面工具.取样式属性('fileSize'),
                    文本度量工具.文件大小文本(自身.文件大小),
                ))
        跑着=自身.阶段==界面阶段运行
        框属性={
            'type':'file',
            'accept':'.zip,application/zip',
            'aria-label':'导出文件',
            'tabindex':'-1',
            '已变更时':自身.选择文件,
            'disabled':'true' if 跑着 else None,
        }
        值节点列表.append(label(
            导入界面工具.取样式属性(None),
            span({},'选择文件…' if 自身.文件 is None else '重新选择'),
            input(导入界面工具.取样式属性('hiddenInput',框属性)),
        ))
        return div(
            导入界面工具.取样式属性('field'),
            span(导入界面工具.取样式属性('label'),'导出文件'),
            div(导入界面工具.取样式属性('value'),*值节点列表),
        )

    def 选择文件(自身,事件:object|None=None):
        '收下第一个文件，并允许同一份再选一次'
        目标=None
        if 事件 != None:
            目标=getattr(事件,'target',None)
        列表=None
        if 目标 != None:
            列表=getattr(目标,'files',None)
        选中=None
        #files 在桥上是数组或 undefined，is None 拦不住 undefined
        if 列表 != None and len(列表)>0:
            选中=列表[0]
        if 目标 != None:
            目标.value=''
        if 选中 == None:
            return
        自身.文件=选中
        名称=getattr(选中,'name',None)
        自身.文件名='' if 名称 == None else str(名称)
        自身.文件大小=导入界面工具.读取文件字节数(选中)
        自身.阶段=界面阶段编辑
        自身.错误=None
        自身.刷新()

    def 工作区行(自身)->object:
        '从注册表列出工作区'
        选项=[option({'value':''},'选择工作区')]
        for 工作区 in 自身.属性['工作区注册表'].列出():
            项属性={'value':str(工作区.标识)}
            if 工作区.标识==自身.工作区标识:
                项属性['selected']='true'
            选项.append(option(项属性,工作区.标题))
        框属性={
            '已变更时':自身.选择工作区,
            'disabled':'true' if 自身.阶段==界面阶段运行 else None,
        }
        return div(
            导入界面工具.取样式属性('field'),
            span(导入界面工具.取样式属性('label'),'工作区'),
            div(导入界面工具.取样式属性('value'),select(导入界面工具.取样式属性('workspaceButton',框属性),*选项)),
        )

    def 选择工作区(自身,事件:object|None=None):
        '记住选中的工作区'
        标识=None
        if 事件 != None:
            目标=getattr(事件,'target',None)
            if 目标 != None:
                标识=getattr(目标,'value',None)
        自身.工作区标识=标识 if isinstance(标识,str) and 标识!='' else None
        自身.阶段=界面阶段编辑
        自身.错误=None
        自身.刷新()

    def 按钮区(自身)->tuple:
        '取消和导入。禁用时不给回调，按钮自带 disabled 属性'
        禁用=自身.阶段==界面阶段运行 or 自身.文件 is None or 自身.工作区标识 is None
        return (
            按钮(子节点='取消',变体='outline',按下=自身.点击_关闭按钮),
            按钮(
                子节点=自身.导入按钮文(),
                变体='primary',
                禁用=禁用,
                按下=None if 禁用 else 自身.点击_导入按钮,
            ),
        )

    def 导入按钮文(自身)->str:
        '进行中显示进度，否则显示导入'
        if 自身.阶段!=界面阶段运行 or 自身.进度 is None:
            return '导入'
        if 自身.进度.阶段==阶段读取:
            return '正在导入…'
        return f'正在导入 {自身.进度.已完成}/{自身.进度.总数}'

    def 进度条(自身)->object:
        '读文件时不定进度，写入时按已完成的会话数'
        进度条属性=导入界面工具.取样式属性('progress',{'aria-label':自身.导入按钮文()})
        if 自身.进度 is not None and 自身.进度.阶段==阶段写入:
            进度条属性['max']=自身.进度.总数 if 自身.进度.总数>0 else 1
            进度条属性['value']=自身.进度.已完成
        return progress(进度条属性)

    def 结果区(自身)->object:
        '导入完成后的三句摘要'
        结果=自身.结果
        段落列表=[p({},f'已导入 {len(结果.会话标识列)} 个会话到工作区 {自身.工作区名}。')]
        if 结果.超限省略数>0:
            段落列表.append(p({},f'{结果.超限省略数} 个较早的会话超出导入上限，未导入。'))
        if len(结果.跳过)>0:
            段落列表.append(p({},f'{len(结果.跳过)} 个会话无法导入。'))
        return div(导入界面工具.取样式属性('summary'),*段落列表)

    def 排回页面(自身,动作:可调用):
        '回页刷新走零延时微任务：导入线程不直接改组件，状态改动排到 D3 上再跑'
        线程调度器.排微任务(动作)

    def 点击_导入按钮(自身,事件:object|None=None):
        '在导入线程里读文件并写入，页面线程只改对话框'
        服务=自身.属性['导入服务']
        工作区=自身.属性['工作区注册表'][自身.工作区标识]
        if 工作区 is None:
            自身.错误='所选工作区已不存在，请重新选择。'
            自身.刷新()
            return
        限额=服务.读取限额()
        自身.工作区名=工作区.标题
        自身.停止门闩=事件门闩()
        自身.占位=None
        自身.阶段=界面阶段运行
        自身.进度=导入进度(阶段读取)
        自身.结果=None
        自身.错误=None
        自身.刷新()
        文件=自身.文件
        窗口=自身.属性['window']
        停止门闩=自身.停止门闩
        最高上传字节=限额.最大上传字节

        def 导入线程():
            '读字节、占槽、写入。结束时回到页面'
            try:
                自身.执行导入(服务,工作区,文件,窗口,停止门闩,最高上传字节)
            except 导入已停止:
                return
            except Exception as 错误:
                自身.显示失败(停止门闩,导入界面工具.格式化失败说明('',说明文本工具.生成说明文本(错误)))

        线程调度器.启动线程('D4',导入线程,'deepseek会话导入')

    def 执行导入(自身,服务:导入服务,工作区:object,文件:object,窗口:object,停止门闩:事件门闩,最高上传字节:int):
        '先查上限和大小，再占槽写入'
        过大文案=f'文件过大：最多 {文本度量工具.文件大小文本(最高上传字节)}。'
        #声明的大小先挡一次，省掉一次整包读取；读回来再按实际字节数挡一次
        大小=导入界面工具.读取文件字节数(文件)
        if 大小 is not None and 大小>最高上传字节:
            自身.显示失败(停止门闩,过大文案)
            return
        if 停止门闩.is_set():
            raise 导入已停止()
        #读字节会占住这条导入线程等页面回调，所以读之前先判一次停止
        try:
            字节=读取文件字节(文件,窗口)
        except 导出来源错误 as 错误:
            自身.显示失败(停止门闩,导入界面工具.格式化失败说明(错误.原因,str(错误)))
            return
        if len(字节)>最高上传字节:
            自身.显示失败(停止门闩,过大文案)
            return
        占位=服务.认领()
        if 占位 is None:
            自身.显示失败(停止门闩,导入界面工具.格式化失败说明('busy',''))
            return
        自身.占位=占位
        try:
            if 停止门闩.is_set():
                占位.停止门闩.set()
                raise 导入已停止()

            def 进度(已完成:int,总数:int):
                '写入过程中的会话计数'
                def 画进度():
                    '把计数画进对话框。停止之后不再回写'
                    if 停止门闩.is_set():
                        return
                    自身.进度=导入进度(阶段写入,已完成,总数)
                    自身.阶段=界面阶段运行
                    自身.刷新()

                自身.排回页面(画进度)

            结果=服务.导入压缩包(字节,工作区,进度,占位)
        except 导入已停止:
            raise
        except 导出来源错误 as 错误:
            自身.显示失败(停止门闩,导入界面工具.格式化失败说明(错误.原因,str(错误)))
            return
        finally:
            #无论成败都放开槽，否则下一次导入会一直报 busy
            服务.释放(占位)
            if 自身.占位 is 占位:
                自身.占位=None

        def 画完成():
            '显示摘要'
            if 停止门闩.is_set():
                return
            自身.阶段=界面阶段完成
            自身.结果=结果
            自身.刷新()

        自身.排回页面(画完成)

    def 显示失败(自身,停止门闩:事件门闩,文案:str):
        '回到编辑态并显示对应文案'
        def 画失败():
            '失败时对话框还开着才改'
            if 停止门闩.is_set():
                return
            自身.阶段=界面阶段编辑
            自身.错误=文案
            自身.刷新()

        自身.排回页面(画失败)

    def 拆除(自身):
        '卸下时停掉还在写的那一次'
        自身.停止门闩.set()
        if 自身.占位 is not None:
            自身.占位.停止门闩.set()
        super().拆除()
