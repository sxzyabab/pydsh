'文件系统调用的当前目录。非智能体调用不设目录，交给提供方默认'

def 会话解析选项(上下文,执行):
    智能体=执行.智能体
    if 智能体 is None:
        工作目录=None
    else:
        工作目录=上下文.workingDirectory.ensure(智能体)#目录消失时回到原项目
    选项={}
    if 工作目录 is not None:
        选项['cwd']=工作目录
    return 选项
