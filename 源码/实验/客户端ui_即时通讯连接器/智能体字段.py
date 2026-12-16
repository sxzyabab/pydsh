'回复智能体的字段：预设、服务商、模型、工作目录。全空表示这个机器人暂时没有智能体'
from pywebbridge.元素 import div,p
from .数据 import 草稿空,草稿问题
from .部件 import 字段,选择字段,分段标题
from .样式_对话框 import 样式模块

__all__=['新建草稿','智能体字段','找模型列']


def 新建草稿(派发):
    '从一条机器人的派发记录读出草稿。没有派发就是四个空字段'
    if 派发 is None:
        return {'agentPreset':'','provider':'','model':'','cwd':''}
    return {
        'agentPreset':派发.get('agentPreset') or '',
        'provider':派发.get('provider') or '',
        'model':派发.get('model') or '',
        'cwd':派发.get('cwd') or '',
    }


def 找模型列(提供方列,提供方标识):
    '这个服务商下面的模型。服务商不在名单里时返回 None，界面退回文字框'
    for 提供方 in 提供方列:
        if 提供方[0]==提供方标识:
            return 提供方[2]
    return None


def 智能体字段(草稿,选择,改字段,工作区列,显示问题):
    '''回复智能体那一段。预设与服务商有名单时出下拉，名单读不到时退回文字框；
    工作目录可以直接填，也可以从已知工作区里挑一个'''
    子=[分段标题('回复消息的 Agent')]
    if 草稿空(草稿):
        子.append(p({'class':'提示','data-dsh-css':样式模块},
            '可以稍后再设置。设置之前，机器人不会回复任何消息。'))
    预设列=选择['预设']
    if 预设列 is None:
        子.append(字段('机器人预设','Agent 预设',草稿['agentPreset'],
            改字段('agentPreset'),占位='预设标识'))
    else:
        子.append(选择字段('机器人预设','Agent 预设',草稿['agentPreset'],预设列,
            改字段('agentPreset')))
    提供方列=选择['提供方']
    if 提供方列 is None:
        子.append(字段('机器人服务商','服务商',草稿['provider'],改字段('provider'),占位='提供方标识'))
        子.append(字段('机器人模型','模型',草稿['model'],改字段('model'),占位='模型标识'))
    else:
        子.append(选择字段('机器人服务商','服务商',草稿['provider'],
            [(提供方[0],提供方[1]) for 提供方 in 提供方列],改字段('provider')))
        模型列=找模型列(提供方列,草稿['provider'])
        if 模型列 is None:
            子.append(字段('机器人模型','模型',草稿['model'],改字段('model'),占位='模型标识'))
        else:
            子.append(选择字段('机器人模型','模型',草稿['model'],模型列,改字段('model')))
    子.append(字段('机器人目录','工作目录',草稿['cwd'],改字段('cwd'),占位='Host 上的绝对路径'))
    目录条目=[(工作区['路径'],工作区['标题']+' · '+工作区['路径']) for 工作区 in 工作区列]
    if len(目录条目)>0:
        选目录=改字段('cwd')

        def 挑工作区(路径):
            '选了一个工作区就等于填了路径'
            选目录(路径)
        子.append(div({'class':'路径行','data-dsh-css':样式模块},
            选择字段('机器人工作区','从工作区挑选','',目录条目,挑工作区,占位文案='选择工作区')))
    if 显示问题:
        问题=草稿问题(草稿)
        if 问题 is not None:
            子.append(p({'class':'问题','data-dsh-css':样式模块,'role':'alert'},问题))
    return div({'class':'段','data-dsh-css':样式模块},*子)
