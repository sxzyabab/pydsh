'给人用的 /timeline。导入不需要模型，也不新开一个智能体工具'
from ..异常 import 时间线错误
from ..记录.记录 import 检查点字节

__all__=['安装命令']

用法=(
    'Use /timeline @plan.timeline.json [--continue] [--copy]. '
    'Quote paths with spaces: @"my plan.timeline.json".'
)


def 安装命令(上下文,存储):
    '命令缝出现之后登记。文件系统不可用时让用户改用界面选择文件'
    def 挂上(范围):
        '登记 timeline 命令，随这条作用域卸下'
        def 处理(载荷):
            '空输入只给用法。导入在智能体空闲时做'
            原文=载荷['rawInput'] if 'rawInput' in 载荷 and 载荷['rawInput'] is not None else ''
            if 原文.strip()=='':
                return {'kind':'success','text':用法}
            输入=原文.strip()
            引用=_路径(输入)
            if 引用 is None:
                return {'kind':'error','text':用法}
            if 引用.startswith('@"'):
                路径=引用[2:-1]
            else:
                路径=引用[1:]
            其余=输入[len(引用):].strip()
            选项=[]
            if 其余!='':
                选项=[段 for 段 in 其余.split() if 段!='']
            if any(旗 not in ('--continue','--copy') for 旗 in 选项) or len(set(选项))!=len(选项):
                return {'kind':'error','text':用法}
            #智能体还在忙，或没有文件系统，就不读文件
            智能体=载荷['agent']
            if 智能体.状态!='idle':
                return {
                    'kind':'error',
                    'text':'Wait for the current turn to finish, or stop it before importing a task tree.',
                }
            文件=智能体.ctx.获取服务('fs',False)
            if 文件 is None:
                return {
                    'kind':'error',
                    'text':'The filesystem is unavailable. Import the checkpoint with the Timeline file picker.',
                }
            #读完检查点再交给存储编辑；编码和业务错误分开回
            try:
                解析选项={}
                工作目录=智能体.session.header.get('cwd')
                if 工作目录 is not None:
                    解析选项['cwd']=工作目录
                目标=文件.解析(路径,解析选项 if len(解析选项)>0 else None)
                字节=文件.读取字节(目标,None,检查点字节)
                内容=字节.decode('utf-8')
                结果=存储.编辑({
                    'action':'import',
                    'sessionId':智能体.session.id,
                    'id':载荷['commandId'],
                    'content':内容,
                    'copy':'--copy' in 选项,
                    'continue':'--continue' in 选项,
                })
            except 时间线错误 as 错误:
                return {'kind':'error','text':str(错误)}
            except UnicodeDecodeError:
                return {'kind':'error','text':'时间线检查点不是 UTF-8 文本'}
            except Exception as 错误:
                return {'kind':'error','text':str(错误)}
            #继续、复用已有副本，拼进成功那一句
            if 结果['action']!='import':
                return {'kind':'error','text':'时间线导入响应不合法'}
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
            return {'kind':'success','text':开头+' ('+结果['tree']+').'+续作}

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


def _路径(输入):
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
