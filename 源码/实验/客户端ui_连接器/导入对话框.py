'''导入对话框：列出 Codex 与 Claude Code 配置里的服务器，勾选后写成新的服务器行。

扫描与写入都由数据层完成；对话框只摊快照、收勾选，并在本地命令上先问一句风险。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,h3,input,label,li,p,span,ul

lazy from ...客户端.ui_基础界面组件 import 组件
lazy from .控制 import 连接器变了
lazy from .样式_连接器 import 样式模块,所有样式

__all__=['导入对话框']

种类文案=frozendict({'codex':'Codex','claude-code':'Claude Code'})
阻断文案=frozendict({
    'app-entry':'由 Codex 应用提供，只能在 Codex 中运行',
    'template':'含有无法保留的 ${…} 表达式',
    'directory':'所属项目目录已不存在',
})
结果文案=frozendict({'已导入':'已导入','跳过':'未导入'})


class 导入对话框(组件):
    '导入对话框。打开时扫一次，勾选与风险确认留在本实例上'
    __样式表__=所有样式
    必需份额=('控制器','关闭')
    __监听事件__=(连接器变了,)#宿主的服务器表换代就重画

    def __init__(自身,属性:dict):
        '用户动过选中之前，用的是扫描算出的默认'
        super().__init__(属性)
        自身.选中=None
        自身.风险=None

    def 读导入(自身)->dict:
        '这一轮的导入状态。份额只在这里取一次'
        return 自身.属性['控制器'].读快照()['导入']

    def 当前选中(自身,预览:dict)->dict:
        '这一轮生效的选中表：用户动过就用用户的，否则用扫描算出的默认'
        if 自身.选中 is None:
            return 预览['选中']
        return 自身.选中

    def 渲染(自身)->object:
        '按阶段画：扫描中、失败、预览、结果，关闭时只剩一个隐藏壳'
        状态=自身.读导入()
        阶段=状态['阶段']
        if 阶段=='完成':
            return 自身.结果页(状态)
        if 阶段=='预览':
            return 自身.预览页(状态)
        if 阶段=='失败':
            return 自身.外框('导入 MCP 服务器',
                [p({'class':'提示','data-dsh-css':样式模块,'role':'alert'},状态['说明'])],
                [button({'type':'button','class':'动作','data-dsh-css':样式模块,'被点击时':自身.点关闭},'关闭')])
        if 阶段=='扫描中':
            return 自身.外框('导入 MCP 服务器',
                [p({'class':'提示','data-dsh-css':样式模块,'role':'status'},'正在读取配置文件…')],
                [button({'type':'button','class':'动作','data-dsh-css':样式模块,'被点击时':自身.点关闭},'取消')])
        return div({'class':'遮盖','data-dsh-css':样式模块,'hidden':True})

    def 外框(自身,标题:str,内容:list,底:list)->object:
        '对话框外壳：遮罩、标题、正文与底栏'
        return div({'class':'遮盖','data-dsh-css':样式模块,'data-导入对话框':''},
            div({'class':'对话框','data-dsh-css':样式模块,'role':'dialog','aria-modal':'true'},
                h3({'class':'标题','data-dsh-css':样式模块},标题),
                *内容,
                div({'class':'底栏','data-dsh-css':样式模块},*底),
            ),
        )

    def 预览页(自身,状态:dict)->object:
        '两个文件各一节，勾选框与阻断标签并列'
        预览=状态['预览']
        选中=自身.当前选中(预览)
        内容=[自身.文件节(预览,选中,文件) for 文件 in 预览['文件']]
        内容.append(p({'class':'述','data-dsh-css':样式模块},
            '只导入名称和地址；请求头、环境变量与认证请在导入后到服务器页面设置。已选 '
            +str(len(选中))+' 台。'))
        if 自身.风险 is not None:
            内容.append(自身.风险区(预览,选中))
        底=[button({'type':'button','class':'动作','data-dsh-css':样式模块,'被点击时':自身.点关闭},'取消')]
        if 自身.风险 is None:
            底.append(button({
                'type':'button','class':'动作','data-dsh-css':样式模块,
                'disabled':len(选中)==0,
                '被点击时':自身.点开始导入,
            },'导入 '+str(len(选中))+' 台'))
        return 自身.外框('导入 MCP 服务器',内容,底)

    def 文件节(自身,预览:dict,选中:dict,文件:dict)->object:
        '一个文件：路径与它的条目。读不到的文件只说一句'
        标题=种类文案.get(文件['种类'],文件['种类'])
        头=div({'class':'节头','data-dsh-css':样式模块},
            h3({'class':'标题','data-dsh-css':样式模块},标题),
            span({'class':'述','data-dsh-css':样式模块},文件['路径']))
        if 文件['状态']=='missing':
            return div({'class':'项目组','data-dsh-css':样式模块},头,
                p({'class':'空句','data-dsh-css':样式模块},'没有找到这个文件'))
        if 文件['状态']=='unreadable':
            说明='无法读取这个文件' if 文件['原因']=='access' else '这个文件解析不了'
            return div({'class':'项目组','data-dsh-css':样式模块},头,
                p({'class':'空句','data-dsh-css':样式模块},说明))
        行=[自身.条目行(预览,选中,自身.条目(预览,标识)) for 标识 in 文件['条目']]
        if len(行)==0:
            行.append(li({'class':'空句','data-dsh-css':样式模块},'没有可导入的服务器'))
        return div({'class':'项目组','data-dsh-css':样式模块},头,
            ul({'class':'列表','data-dsh-css':样式模块},*行))

    def 条目(自身,预览:dict,标识:str)->dict:
        '按标识在预览里找一条'
        for 项 in 预览['条目']:
            if 项['标识']==标识:
                return 项
        raise KeyError(标识)

    def 条目行(自身,预览:dict,选中:dict,项:dict)->object:
        '一条服务器：勾选框、名字，与阻断或停用的标签'
        阻断=项['阻断']
        勾选=选中.get(项['名称'])==项['标识']
        框属性={'type':'checkbox','class':'勾选'}
        if 勾选:
            框属性['checked']=True
        if 阻断 is not None:
            框属性['disabled']=True
        框属性['已变更时']=自身.点勾选(预览,项,勾选)
        标签=[]
        if 阻断 is not None:
            if 阻断 is None:
                阻断句=''
            else:
                种类=阻断.get('kind')
                if 种类 in 阻断文案:
                    阻断句=阻断文案[种类]
                elif 种类=='transport':
                    阻断句='不支持 '+str(阻断.get('detail'))+' 连接方式'
                elif 种类=='environment':
                    阻断句='在 Codex 环境 '+str(阻断.get('detail'))+' 中运行，不在这台电脑上'
                elif 种类=='entry':
                    阻断句='配置项 '+str(阻断.get('detail'))+' 缺失或无法使用'
                elif 种类=='name-taken':
                    阻断句='名称与已有的服务器冲突'
                elif 种类=='draft':
                    阻断句='这台服务器所需的配置表单存不下'
                else:
                    阻断句='无法导入'
            标签.append(span({'class':'标签','data-dsh-css':样式模块},'无法导入：'+阻断句))
        elif 项['停用']:
            标签.append(span({'class':'标签','data-dsh-css':样式模块},'已停用，导入后会启用'))
        if 项['项目'] is not None:
            标签.append(span({'class':'标签','data-dsh-css':样式模块},'项目'))
        return li({'class':'项','data-dsh-css':样式模块},
            label({},input(框属性),span({},项['名称'])),
            *标签)

    def 点勾选(自身,预览:dict,项:dict,原勾选:bool)->可调用:
        '勾上或取消一条。同名的那一条让位'
        def 已变更(_事件:object=None):
            '换本地选中表并重画'
            当前=dict(自身.当前选中(预览))
            if 原勾选:
                当前.pop(项['名称'],None)
            else:
                当前[项['名称']]=项['标识']
            自身.选中=当前
            自身.刷新()
        return 已变更

    def 风险区(自身,预览:dict,选中:dict)->object:
        '本地命令的风险确认。勾上才能导入'
        勾属性={'type':'checkbox','class':'勾选'}
        if 自身.风险 is True:
            勾属性['checked']=True
        勾属性['已变更时']=自身.点风险
        命令列=[]
        for 项 in 预览['条目']:
            if 选中.get(项['名称'])!=项['标识']:
                continue
            if 项['草稿'] is not None and 项['草稿'].传输=='stdio':
                命令列.append(项['名称'])
        return div({'class':'项目组','data-dsh-css':样式模块},
            p({'class':'提示','data-dsh-css':样式模块,'role':'alert'},
                '导入后，本机会以你的用户权限直接运行这些命令：'+'、'.join(命令列)+'。只导入你信任的命令。'),
            label({'class':'项','data-dsh-css':样式模块},
                input(勾属性),span({},'我了解这些命令会以我的权限运行')),
            div({'class':'底栏','data-dsh-css':样式模块},
                button({'type':'button','class':'动作','data-dsh-css':样式模块,
                    '被点击时':自身.取消风险},'返回'),
                button({'type':'button','class':'动作','data-dsh-css':样式模块,
                    'disabled':自身.风险 is not True,
                    '被点击时':自身.点确认导入},'确认并导入'),
            ),
        )

    def 点风险(自身,_事件:object=None):
        '勾上或取消风险确认'
        自身.风险=自身.风险 is not True
        自身.刷新()

    def 取消风险(自身,_事件:object=None):
        '退出风险确认，回到预览'
        自身.风险=None
        自身.刷新()

    def 点开始导入(自身,_事件:object=None):
        '先看选中的里有没有本地命令。有就先问一句'
        状态=自身.读导入()
        预览=状态['预览']
        选中=自身.当前选中(预览)
        有命令=False
        for 项 in 预览['条目']:
            if 选中.get(项['名称'])!=项['标识']:
                continue
            if 项['草稿'] is not None and 项['草稿'].传输=='stdio':
                有命令=True
                break
        if 有命令:
            自身.选中=dict(选中)
            自身.风险=False
            自身.刷新()
            return
        自身.做导入(选中)

    def 点确认导入(自身,_事件:object=None):
        '风险确认之后真的写'
        预览=自身.读导入()['预览']
        自身.做导入(自身.当前选中(预览))

    def 做导入(自身,选中:dict):
        '让数据层写'
        自身.风险=None
        自身.属性['控制器'].执行导入(选中)

    def 结果页(自身,状态:dict)->object:
        '每一条的结果：已导入或未导入，连同原因'
        行=[]
        for 项 in 状态['结果']:
            文案=结果文案.get(项['结果'],项['结果'])
            说明='' if 项['说明']=='' else '：'+项['说明']
            行.append(li({'class':'项','data-dsh-css':样式模块},
                span({'class':'名','data-dsh-css':样式模块},项['名称']),
                span({'class':'述','data-dsh-css':样式模块},文案+说明)))
        return 自身.外框('导入结果',
            [ul({'class':'列表','data-dsh-css':样式模块},*行)],
            [button({'type':'button','class':'动作','data-dsh-css':样式模块,'被点击时':自身.点关闭},'完成')])

    def 点关闭(自身,_事件:object=None):
        '收起对话框。数据层的状态由页签那一边收'
        自身.属性['关闭']()
