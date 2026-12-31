'在调用会话既有文件政策下，运行有时限、不经 shell 的命令'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...工具.线程调度 import 线程调度器
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .配置 import 工作树配置
lazy from ...工具.超时 import 超时原因
lazy from .类型 import 工作树命令失败,工作树输出过大,命令结局
lazy from ...子进程.子进程 import 启动规格,三路输入输出,收集模式,进程环境
__all__=['工作树命令工具']

git清空键=(#清掉继承的仓库、属性树、命令行配置与替换引用选择器
    'GIT_DIR','GIT_WORK_TREE','GIT_COMMON_DIR','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY',
    'GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_CONFIG','GIT_CONFIG_PARAMETERS','GIT_CONFIG_COUNT',
    'GIT_CEILING_DIRECTORIES','GIT_PREFIX','GIT_SHALLOW_FILE','GIT_GRAFT_FILE',
    'GIT_REPLACE_REF_BASE','GIT_ATTR_SOURCE',
)
工作树超时码='WORKTREE_TIMEOUT'#命令截止的超时码

class 工作树命令工具:
    '在调用会话既有文件政策下运行有时限、不经 shell 的命令'
    @staticmethod
    def 运行命令(上下文:上下文,配置:工作树配置,政策:object,工作目录:str,参数表:list,允许退出码:object=None,环境:dict|None=None)->命令结局:
        '墙钟到点只记下超时，等进程自己结束后再抛。返回有界标准输出与退出码'
        if 允许退出码 is None:
            允许退出码=(0,)
        if 环境 is None:
            环境={}
        超时了=None
        已收尾=False
        def 到期():
            '到点只记下超时，不杀掉进程'
            nonlocal 超时了
            if 已收尾:
                return
            if 超时了 is None:
                超时了=超时原因(工作树超时码,配置.超时毫秒)
        定时=线程调度器.排期(配置.超时毫秒,到期)
        try:
            #解析可执行文件。完全放开原样执行，其余把政策收成字典交给沙箱
            程序=上下文.subprocess.解析可执行文件(参数表[0],None,None)
            命令=[程序]+list(参数表[1:])
            if 政策.模式=='danger-full-access':
                包装=命令
            else:
                隔离政策={
                    'mode':政策.模式,
                    'workspaceRoot':政策.工作区根,
                    'additionalWritableRoots':政策.附加可写根,
                    'sessionId':政策.会话号,
                }
                包装=上下文.sandbox.隔离(命令,隔离政策,None)['argv']

            #清空继承的 Git 选择器，再盖上本命令环境
            子环境={}
            for 环境名 in git清空键:
                子环境[环境名]=None
            子环境['GIT_TERMINAL_PROMPT']='0'#不弹交互提示
            子环境['GIT_LFS_SKIP_SMUDGE']='1'#不拉取 LFS 大文件
            子环境.update(环境)
            #按输出上限启动受管进程
            句柄=上下文.subprocess.启动(启动规格(
                tuple(包装),
                工作目录,
                三路输入输出('ignore',收集模式(配置.输出字节),收集模式(配置.输出字节)),
                配置.宽限毫秒,
                进程环境.从原始(子环境),
            ))
            try:
                #等退出事实。到点抛超时；退出码不在允许表，或标准输出被截断，则抛工作树错误
                句柄.完成.wait()
                结局=句柄.退出事实[0]
                已收尾=True
                if 超时了 is not None:
                    raise 超时了
                收集=句柄.收集
                标准出=收集.标准输出.自偏移读取(0)
                标准误=收集.标准错误.自偏移读取(0)
                退出码=结局.退出码
                if 退出码 is None or 退出码 not in 允许退出码:
                    标记=结局.信号 if 结局.信号 is not None else 退出码
                    raise 工作树命令失败('工作树命令失败（'+str(标记)+'）：'+标准误.文本.strip())
                if 标准出.有损:
                    raise 工作树输出过大('工作树命令输出超过 maxOutputBytes')
                return 命令结局(标准出.文本,退出码)
            finally:
                #进程树自己结束前不返回
                句柄.等待退出()
        finally:
            定时()#卸下墙钟
