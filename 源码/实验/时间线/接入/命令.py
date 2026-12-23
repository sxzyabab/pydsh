'给人用的 /timeline。导入不需要模型，也不新开一个智能体工具'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..异常 import 时间线错误
from ..记录.记录 import 检查点字节
from ....交互.命令 import 命令成功结果,命令失败结果
from ....文件系统.文件系统 import 解析选项 as 文件系统解析选项
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....交互.命令 import 命令调用
    from ..存储.存储 import 时间线存储

__all__=['命令工具']

用法=(
    'Use /timeline @plan.timeline.json [--continue] [--copy]. '
    'Quote paths with spaces: @"my plan.timeline.json".'
)


class 命令工具:
    '给人用的 /timeline 命令登记与路径解析'
    @staticmethod
    def 安装(上下文:上下文,存储:时间线存储):
        '命令缝出现之后登记。文件系统不可用时让用户改用界面选择文件'
        def 挂上(范围:上下文):
            '登记 timeline 命令，随这条作用域卸下'
            def 处理(载荷:命令调用)->命令成功结果 |命令失败结果:
                '空输入只给用法。导入在智能体空闲时做'
                原文=载荷.原文 if 载荷.原文 is not None else ''
                if 原文.strip()=='':
                    return 命令成功结果(用法)
                输入=原文.strip()
                引用=命令工具.解析路径(输入)
                if 引用 is None:
                    return 命令失败结果(用法)
                if 引用.startswith('@"'):
                    路径=引用[2:-1]
                else:
                    路径=引用[1:]
                其余=输入[len(引用):].strip()
                选项=[]
                if 其余!='':
                    选项=[段 for 段 in 其余.split() if 段!='']
                if any(旗 not in ('--continue','--copy') for 旗 in 选项) or len(set(选项))!=len(选项):
                    return 命令失败结果(用法)
                智能体=载荷.智能体
                if 智能体.状态!='idle':
                    return 命令失败结果('Wait for the current turn to finish, or stop it before importing a task tree.')
                文件=智能体.ctx.获取服务('fs',False)
                if 文件 is None:
                    return 命令失败结果('The filesystem is unavailable. Import the checkpoint with the Timeline file picker.')
                try:
                    工作目录=智能体.session.header.get('cwd')
                    目标=文件.解析(路径,文件系统解析选项(工作目录))
                    字节=文件.读取字节(目标,检查点字节)
                    内容=字节.decode('utf-8')
                    结果=存储.编辑({
                        'action':'import',
                        'sessionId':智能体.session.id,
                        'id':载荷.配对标识,
                        'content':内容,
                        'copy':'--copy' in 选项,
                        'continue':'--continue' in 选项,
                    })
                except 时间线错误 as 错误:
                    return 命令失败结果(str(错误))
                except UnicodeDecodeError:
                    return 命令失败结果('时间线检查点不是 UTF-8 文本')
                except Exception as 错误:
                    return 命令失败结果(str(错误))
                if 结果['action']!='import':
                    return 命令失败结果('时间线导入响应不合法')
                if '--continue' in 选项:
                    if 结果['notified']:
                        续作=' Continuation requested.'
                    else:
                        续作=' Check the conversation before requesting continuation again.'
                else:
                    续作=''
                if 结果['reused']:
                    开头='Opened the existing copy'
                else:
                    开头='Imported the task tree'
                return 命令成功结果(开头+' ('+结果['tree']+').'+续作)

            def 登记():
                '命令随作用域卸下'
                return 范围.commands.登记({
                    'name':'timeline',
                    'description':'Open Timeline or import a task-tree checkpoint',
                    'input':{'hint':'@checkpoint.timeline.json [--continue] [--copy]'},
                    'handler':处理,
                })

            范围.副作用(登记,'timeline: checkpoint command')

        上下文.依赖启动(['commands'],挂上)

    @staticmethod
    def 解析路径(输入:str)->str|None:
        '第一个参数必须是 @路径 或 @"带空格的路径"'
        if len(输入)<2 or 输入[0]!='@':
            return None
        if 输入[1]=='"':
            结束=输入.find('"',2)
            if 结束<0:
                return None
            if 结束+1<len(输入) and not 输入[结束+1].isspace():
                return None
            return 输入[:结束+1]
        结束=1
        while 结束<len(输入) and not 输入[结束].isspace():
            if 输入[结束]=='"':
                return None
            结束+=1
        return 输入[:结束]
