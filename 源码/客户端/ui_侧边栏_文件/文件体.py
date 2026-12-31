from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import re
lazy from dataclasses import dataclass as 数据类
lazy from threading import Thread as 线程
lazy from pywebbridge.元素 import button,div,li,p,span,ul,元素
lazy from ..ui_基础界面组件 import 具名图标
lazy from ..ui_基础界面组件 import 文件类型字形,文件类型分类
lazy from ..ui_基础界面组件 import 悬停提示,锚名工具
lazy from ..ui_基础界面组件 import 组件,组件工具
lazy from ..ui_基础界面组件 import 路径显示
lazy from ..ui_侧边栏_右侧 import 页签变了,快捷键变了
lazy from ...工具.工作区路径 import 工作区路径工具
lazy from .存储 import 文件树变了,会话列表变了
lazy from .样式_文件体 import 样式模块,所有样式
__all__=['文件体','样式模块','所有样式']


@数据类(frozen=True)
class 文件标签簿:
    '这一页按标签记下的文件体，以及正在播种的标签'
    按标签:dict
    播种中:set


_数字段=re.compile(r'([0-9]+)',re.ASCII)

class 失败工具:
    '从列目录失败里取出码，并收成一行说明'

    @staticmethod
    def 失败码(失败:object)->object:
        'RemoteFailure 的 code。对象或 dict 都行'
        if isinstance(失败,dict):
            return 失败.get('code')
        return getattr(失败,'code',None)

    @staticmethod
    def 失败行(失败:object)->str:
        '用目录口吻说明为什么列不出'
        码=失败工具.失败码(失败)
        if 码=='workspace-file/not-found':
            return '这个目录不在了。可能已被移动或删除。'
        if 码=='workspace-file/outside-workspace':
            return '这个目录在工作区之外，侧栏不会读取它。'
        if 码=='workspace-file/not-directory':
            return '这不是一个目录。'
        if isinstance(失败,dict):
            消息=失败.get('message','')
        elif hasattr(失败,'message'):
            消息=失败.message
        else:
            消息=str(失败)
        return f'读取失败：{消息}'


class 图标工具:
    '给共享图标套上本模块的样式标记'

    @staticmethod
    def 图标(函数:可调用,类名:str)->object:
        '共享图标留在描述里，由上层一次创建'
        属性={'data-dsh-css':样式模块}
        if 类名!='':
            属性['class']=类名
        return 函数(属性)


class 说明工具:
    '造文件树里的一行说明'

    @staticmethod
    def 说明(种类:str,文本:str,码:object=None)->元素:
        '一行说明'
        属性={'class':'note','data-dsh-css':样式模块,'data-files-row':种类}
        if 码 is not None:
            属性['data-files-code']=str(码)
        return li(属性,文本)

class 文件体(组件):
    '会话工作区根和已经打开的下级'
    __样式表__=所有样式
    需要页面能力=True#页签簿与命令绑定都走窄门面
    必需份额=('页签','存储','会话面')
    __监听事件__=(页签变了,文件树变了,会话列表变了,快捷键变了)#页签、目录树或会话列表变了就重算

    def __init__(自身,属性:dict|None=None):
        '只记登记身份'
        super().__init__(属性 if isinstance(属性,dict) else {})
        自身.释放命令=None
        自身.已播种=False
        自身.标签标识=None
        自身.树=None
        自身.会话标识=None
        自身.标签动作=None
        自身.重读锚名=锚名工具.新锚名('文件重读')#锚名一次算定，按钮与气泡写同一个字符串
        自身.重读悬停=False#指针停在重读钮上时说明才显示

    def 悬停重读(自身,进入:bool):
        '指针进入或离开重读钮。只有变了才刷新'
        if 自身.重读悬停==进入:
            return
        自身.重读悬停=进入
        自身.刷新()

    def 进入重读(自身,事件:object=None):
        '指针停在重读钮上'
        自身.悬停重读(True)

    def 离开重读(自身,事件:object=None):
        '指针离开重读钮'
        自身.悬停重读(False)

    def 子组件(自身)->tuple:
        '重读按钮的说明。快捷键取自这一轮的页签'
        信息=自身.属性['页签'].读()
        快捷=信息['tab'].get('refreshShortcut')
        键=None
        if isinstance(快捷,dict):
            键=快捷.get('keys')
        return (('重读提示',悬停提示,{
            '锚名':自身.重读锚名,
            '标签':'重新读取',
            '快捷键':键,
            '方位':'bottom',
            '打开':自身.重读悬停,
        }),)

    def 卸载附加(自身):
        '离开前放开命令'
        if 自身.释放命令 is not None:
            自身.释放命令()
            自身.释放命令=None

    def 拆除(自身):
        '槽位卸下时放开命令'
        自身.卸载附加()
        super().拆除()

    def 切换目录(自身,父路径:str,路径:str):
        '展开或折叠交给面'
        自身.属性['toggle'](自身.标签标识,父路径,路径,自身.树['expanded'])

    def 打开文件(自身,路径:str):
        '用树根拼会话文件地址并打开'
        地址=工作区路径工具.文件地址为(自身.会话标识,自身.树['root'],路径)
        自身.标签动作['openResource'](地址)

    def 重新读取(自身,_事件:object=None):
        '按展开集重新列举，不收起目录'
        自身.属性['refresh'](自身.标签标识)

    def 点击_自动开关(自身,事件:object=None):
        '切换自动刷新'
        树=自身.树
        自身.属性['setAutoRefresh'](自身.标签标识,not 树['autoRefresh'])

    def 登记(自身,属性:dict)->object:
        '读这一轮的页签、会话与树，必要时播种'
        #页签、会话工作目录和这一标签的树在这一轮读一次
        能力=属性['页面能力']
        信息=属性['页签'].读()
        签=信息['tab']
        标签标识=签['id']
        标签动作=签['actions']
        会话标识=属性['会话标识']
        快照表=属性['会话面'].list.取快照()
        按=快照表['byId'] if isinstance(快照表,dict) and 'byId' in 快照表 else {}
        行=按.get(会话标识)
        if isinstance(行,dict) and 'cwd' in 行:
            工作目录=行['cwd']
        else:
            工作目录=None
        def 取树(库:dict)->dict|None:
            '这一标签的树。还没播种是 None'
            按=库['byTab']
            if 标签标识 not in 按:
                return None
            return 按[标签标识]
        状态=取树(属性['存储'].读快照())
        def 空标签簿()->文件标签簿:
            '这一页的文件体登记，第一次用时才建'
            return 文件标签簿(按标签={},播种中=set())
        标签簿=能力.取页状态('文件体',空标签簿)
        _按标签=标签簿.按标签
        _播种中=标签簿.播种中
        旧=_按标签.get(标签标识)
        if 旧 is not None and 旧 is not 自身:
            旧.卸载附加()
        _按标签[标签标识]=自身
        自身.标签标识=标签标识
        自身.会话标识=会话标识
        自身.标签动作=标签动作
        自身.树=状态
        自身.已播种=状态 is not None
        if 状态 is not None:
            _播种中.discard(标签标识)
        if 自身.释放命令 is None:
            def 刷新命令():
                '命令面板或快捷键触发的重新读取'
                自身.属性['refresh'](自身.标签标识)
            自身.释放命令=标签动作['bindCommands']({'refresh':刷新命令})
        #树还没来、有工作目录、并且这一标签还没在播种，才在铺完后播种
        if 状态 is None and 工作目录 is not None and 标签标识 not in _播种中:
            _播种中.add(标签标识)
            def 播种(标识:object=标签标识,目录:object=工作目录,起:可调用=属性['start']):
                '铺完后再播种，避免写存储时重入这一次绘制'
                起(标识,目录)
            线=线程(target=播种,daemon=True)
            线.start()
        return 工作目录

    def 计算根属性(自身,状态:dict|None)->dict:
        '没有工作目录时是状态外壳，有树时是树外壳'
        if 状态 is None:
            return {
                'class':'status',
                'data-dsh-css':样式模块,
                'data-files-state':'no-workspace',
            }
        return {
            'class':'root',
            'data-dsh-css':样式模块,
            'data-files-state':'tree',
            'data-files-root':状态['root'],
        }

    def 计算头部(自身,签:dict,状态:dict)->文件体头部:
        '路径、自动刷新与重读，以及交给宿主的动作'
        快捷=签.get('refreshShortcut')
        无障碍=None
        if isinstance(快捷,dict):
            无障碍=快捷.get('aria')
        动作=自身.属性['renderSlot']('sidebar.right.tab.files.actions',
            {'absolutePath':状态['root']})
        return 文件体头部(
            根路径=状态['root'],
            自动刷新=状态['autoRefresh'],
            自动提示='关闭自动刷新' if 状态['autoRefresh'] else '开启自动刷新',
            快捷无障碍=无障碍,
            动作=动作,
            重读提示坑=自身.取坑('重读提示'),
            重读锚名=自身.重读锚名,
            点击自动开关=自身.点击_自动开关,
            点击重读=自身.重新读取,
            进入重读=自身.进入重读,
            离开重读=自身.离开重读,
        )

    def 渲染(自身)->元素:
        '无工作目录给说明，有树给头与各级行'
        属性=自身.属性
        工作目录=自身.登记(属性)
        if 工作目录 is None:
            return div(自身.计算根属性(None),
                p({'class':'statusLine','data-dsh-css':样式模块},
                    '这个会话没有工作区目录。'),
            )
        状态=自身.树
        if 状态 is None:
            return div(自身.计算根属性(None))
        return div(自身.计算根属性(状态),
            自身.计算头部(属性['页签'].读()['tab'],状态),
            div({
                'class':'body',
                'data-dsh-css':样式模块,
                'data-files-body':'true',
            },ul({'class':'level','data-dsh-css':样式模块},
                *自身.层行(状态['root'],状态))),
        )

    def 层行(自身,路径:str,状态:dict)->list:
        '一级的全部行。目录展开时递归带出下一级'
        级表=状态['levels']
        级=级表.get(路径)
        if 级 is None or 级['kind']=='loading':
            return [说明工具.说明('loading','正在读取…')]
        if 级['kind']=='failed':
            return [说明工具.说明('failed',失败工具.失败行(级['failure']),失败工具.失败码(级['failure']))]
        行=[]
        if 'failure' in 级 and 级['failure'] is not None:
            行.append(说明工具.说明('failed',失败工具.失败行(级['failure'])))
        def 排序键(项:dict)->tuple:
            '目录在前。名称按数字段比较，使 file2 排在 file10 前'
            段=[]
            for 部 in _数字段.split(项['name']):
                if 部=='':
                    continue
                if 部.isdigit():
                    段.append((1,int(部)))
                else:
                    段.append((0,部.casefold()))
            组=0 if 项['type']=='directory' else 1
            return (组,段)
        条目列表=sorted(级['level']['entries'],key=排序键)
        if len(条目列表)==0:
            行.append(说明工具.说明('empty','空目录'))
        for 项 in 条目列表:
            行.append(自身.条目(路径,项,状态))
        if 级['level']['truncated']:
            行.append(说明工具.说明('truncated','条目太多，只显示了一部分。'))
        return 行

    def 条目(自身,父路径:str,项:dict,状态:dict)->元素:
        '一行。目录可展开，文件可打开，其它类型只展示'
        #父目录末尾的斜杠先去掉，再拼这一项的名字
        路径=re.sub(r'[/\\]+$','',父路径)+'/'+项['name']
        类型=项['type']
        名=span({'class':'name','data-dsh-css':样式模块},项['name'])
        if 类型=='directory':
            展开=路径 in 状态['expanded']
            钮=button({
                'class':'row',
                'data-dsh-css':样式模块,
                'type':'button',
                'aria-expanded':'true' if 展开 else 'false',
                '被点击时':自身.绑定切换目录(父路径,路径),
            },图标工具.图标(具名图标.开文件夹16 if 展开 else 具名图标.关文件夹16,'icon'),名)
            if 展开:
                return li(
                    {'class':'item','data-dsh-css':样式模块,'data-files-path':路径,'data-files-entry':'directory'},
                    钮,
                    ul({'class':'level','data-dsh-css':样式模块},*自身.层行(路径,状态)),
                )
            return li(
                {'class':'item','data-dsh-css':样式模块,'data-files-path':路径,'data-files-entry':'directory'},
                钮,
            )
        if 类型=='file':
            图=文件类型字形(类别=文件类型分类.分类文件类型(项['name']),尺寸=16,附加类='fileIcon')
            图.setAttribute('data-dsh-css',样式模块)
            钮=button({
                'class':'row',
                'data-dsh-css':样式模块,
                'type':'button',
                '被点击时':自身.绑定打开文件(路径),
            },图,名)
            return li({'class':'item','data-dsh-css':样式模块,'data-files-path':路径,'data-files-entry':'file'},钮)
        return li(
            {'class':'item','data-dsh-css':样式模块,'data-files-path':路径,'data-files-entry':'other'},
            span({
                'class':'row other',
                'data-dsh-css':样式模块,
                'aria-disabled':'true',
                'title':'这不是文件或目录，没法打开。',
            },名),
        )

    def 绑定切换目录(自身,父路径:str,路径:str)->可调用:
        '每一行目录配一个只认自己路径的回调'
        def 点击_目录(事件:object=None):
            自身.切换目录(父路径,路径)
        return 点击_目录

    def 绑定打开文件(自身,路径:str)->可调用:
        '每一个文件配一个只认自己路径的回调'
        def 点击_文件(事件:object=None):
            自身.打开文件(路径)
        return 点击_文件


class 文件体头部(div):
    '路径、自动刷新与重读，以及交给宿主的动作'

    def __init__(自身,根路径:str,自动刷新:bool,自动提示:str,快捷无障碍:str|None,动作:object,
            重读提示坑:object,重读锚名:str,点击自动开关:可调用,点击重读:可调用,进入重读:可调用,离开重读:可调用):
        重读属性={
            'class':'tool',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-label':'重新读取',
            'data-files-reload':'true',
            '被点击时':点击重读,
            '指针进入时':进入重读,
            '指针离开时':离开重读,
        }
        if 快捷无障碍 is not None:
            重读属性['aria-keyshortcuts']=快捷无障碍
        头子=[
            路径显示(根路径,额外属性={
                'style':'margin-right:12px',
                'data-files-path':'true',
            }),
            span({'hidden':True},button({
                'class':'tool',
                'data-dsh-css':样式模块,
                'type':'button',
                'aria-label':'自动刷新',
                'aria-pressed':'true' if 自动刷新 else 'false',
                'data-files-auto-refresh':'true',
                'title':自动提示,
                '被点击时':点击自动开关,
            },图标工具.图标(具名图标.暂停16 if 自动刷新 else 具名图标.播放16,''))),
            button(重读属性,图标工具.图标(具名图标.刷新16,''),样式={'anchor-name':重读锚名}),
            重读提示坑,
        ]
        if 组件工具.是页面节点(动作):
            头子.append(动作)
        super().__init__({'class':'header','data-dsh-css':样式模块},*头子)
