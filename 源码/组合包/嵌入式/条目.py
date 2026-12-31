'与表面无关的基础插件行：一个进程一棵树的共用底盘'
from __future__ import annotations
lazy import os

__all__=['计划模式指导','基础条目工具']

计划模式指导=(
    '你处于计划模式。在用户通过 exit_plan_mode 批准计划，或切换会话模式之前，保持计划模式。'
    '要求实施改动的祈使语气表示规划实现方式，而不是执行。'
    '先探查。用非改写的读取、搜索和静态分析，让计划立足于实际仓库。'
    '不要编辑或写入文件、更改配置，或以其他方式执行计划。'
    '让计划在决策上完整：写明目标与成功标准，按子系统分组改动，'
    '覆盖边界情况、失败模式、测试和明确假设。'
    '准备好后，调用 exit_plan_mode，把完整计划 markdown 作为该次响应中唯一且最后的工具调用。'
)


class 基础条目工具:
    '按依赖序给出基础插件行'

    @staticmethod
    def 基础条目(主目录:str,工作根:str)->list:
        '按依赖序给出基础插件行。每项是 (标识,模块,配置)'
        from ...内核 import 会话,工具,工具注册表_原生,智能体,智能体_默认模型,智能体循环,系统提示词
        from ...存储 import 存储,存储_json,存储域,全局对象存储
        from ...会话 import (
            会话持久化_sqlite,会话投影,会话投影缓存,会话日志_deepseek,会话标题,
            会话标题_首提示词_llm,会话检查点策略,工作目录,
        )
        from ...上下文 import 工作目录上下文,工作区根目录上下文,工作区预探索
        from ...会话检索 import 会话查询_sqlite
        from ...工作区 import 工作区
        from ...附件 import 本地附件
        from ...后台任务 import 本地任务,工具_任务
        from ...文件系统 import 文件系统沙盒,文件系统工具,文件搜索工具,字符串替换工具
        from ...子进程 import 本地子进程
        from ...沙盒 import 本地沙盒,沙盒策略
        from ...命令 import 命令_环境,powershell沙盒
        from ...终端 import 终端 as 终端包
        from ...模型后端 import (
            llm,llm_deepseek,deepseek_llm_api_扩展,llm_retry,token计数器,
        )
        from ...交互 import 用户审批,权限预设,用户提问,命令,工具_询问用户
        from ...上下文 import 智能体命令
        from ...技能 import 技能,技能_文件系统,技能_office,工具_技能
        from ...目标 import 目标,目标_轮次驱动,命令_目标,工具_目标
        from ...plan模式 import plan模式
        from ...压缩 import 基础压缩,命令_压缩,图片省略,工具结果裁剪
        from ...团队 import 智能体团队,工具_智能体团队
        from ...子智能体 import (
            子智能体,子智能体_spawn_in_process,子智能体_fork,子智能体工具,子智能体控制工具,
        )
        from ...护栏 import 超时策略,重复工具提醒
        from ...工具输出 import 溢出_本地,溢出策略
        from ...待办 import 工具_待办
        from ...web import web,web搜索_deepseek,web_deepseek_api,http请求,工具_web
        from ...mcp import mcp资源
        from ...账号 import deepseek账号
        from ...凭据 import 本地凭据

        会话库目录=os.path.join(主目录,'存储','会话')#SQLite 会话库所在目录
        会话库路径=os.path.join(会话库目录,'会话.sqlite')#默认会话库文件
        存储根=os.path.join(主目录,'存储','域')#键值域存储根目录
        对象库根=os.path.join(主目录,'存储','通用存储','全局对象存储')#内容寻址对象库根目录，布局见 .文档/存储架构

        return [
            #一、最底层服务
            ('sessions',会话,None),
            ('storage',存储,None),
            ('storage-json',存储_json,{'root':存储根}),
            ('storage-domain',存储域,{'backend':'json'}),
            ('object-store',全局对象存储,{'root':对象库根}),
            ('session-persistence',会话持久化_sqlite,{'path':会话库路径}),
            ('session-projection',会话投影,None),
            ('session-projection-cache',会话投影缓存,None),
            ('session-log-deepseek',会话日志_deepseek,None),
            ('workspace',工作区,None),
            ('attachments',本地附件,{'dshHome':主目录}),
            ('jobs',本地任务,{}),
            #二、执行环境
            ('subprocess',本地子进程,None),
            ('sandbox',本地沙盒,None),
            ('sandbox-policy',沙盒策略,{'mode':'workspace-write','workspaceRoot':工作根}),
            ('fs-sandbox',文件系统沙盒,{'cwd':工作根,'diffBasisMaxBytes':8*1024*1024}),
            ('shell-env',命令_环境,None),
            ('shell',powershell沙盒,None),
            ('terminals',终端包,None),
            #不挂 tool-pwsh：命令执行只留给人类，模型侧没有 pwsh 工具
            #三、模型
            ('llm',llm,{}),
            ('deepseek-llm-api-extensions',deepseek_llm_api_扩展,None),
            ('llm-retry',llm_retry,None),
            ('llm-deepseek',llm_deepseek,None),
            ('token-meter',token计数器,{}),
            #四、内核编排
            ('system-prompt',系统提示词,{}),
            ('tools',工具,None),
            ('tool-registry-native',工具注册表_原生,None),
            ('agents',智能体,None),
            ('agent-default-model',智能体_默认模型,{'provider':'deepseek-official','model':'deepseek-flash'}),
            ('agent-loop',智能体循环,{}),
            ('user-questions',用户提问,None),
            ('tool-ask-user',工具_询问用户,None),
            ('session-title',会话标题,{'fallbackMaxWords':5,'fallbackMaxBytes':40,'maxTitleBytes':80}),
            ('session-title-llm',会话标题_首提示词_llm,{
                'targetWords':5,'targetCjkCharacters':10,'maxInputBytes':4096,
                'maxOutputTokens':4096,'timeoutMs':60000,
            }),
            ('session-checkpoint-policy',会话检查点策略,None),
            ('working-directory',工作目录,None),
            ('working-directory-context',工作目录上下文,None),
            ('workspace-root-context',工作区根目录上下文,None),
            ('workspace-preexplore',工作区预探索,None),
            ('session-query-sqlite',会话查询_sqlite,{'path':':memory:','openAt':'never'}),
            #五、工具
            ('tool-jobs',工具_任务,None),
            ('tool-fs',文件系统工具,None),
            ('tool-fs-search',文件搜索工具,{'sampleOverCapGlobResults':False}),
            ('tool-str-replace-editor',字符串替换工具,None),
            ('agent-instructions',智能体命令,{'maxBytes':65536}),
            ('skill',技能,None),
            ('skill-filesystem',技能_文件系统,None),
            ('skill-office',技能_office,None),
            ('tool-skill',工具_技能,None),
            ('commands',命令,None),
            ('goal',目标,None),
            ('goal-round-driver',目标_轮次驱动,None),
            ('command-goal',命令_目标,None),
            ('tool-goal',工具_目标,{}),
            ('plan-mode',plan模式,{'section':计划模式指导}),
            ('compaction-basic',基础压缩,None),
            ('command-compact',命令_压缩,None),
            ('image-offload',图片省略,None),
            ('tool-result-pruner',工具结果裁剪,None),
            ('subagent',子智能体,None),
            ('agent-team',智能体团队,{'defaultEnabled':True}),
            ('tool-agent-team',工具_智能体团队,{}),
            ('subagent-spawn-in-process',子智能体_spawn_in_process,{'providerName':'spawn'}),
            ('subagent-fork-in-process',子智能体_fork,{'providerName':'fork'}),
            ('tool-subagent-control',子智能体控制工具,{'interrupt':False}),
            ('tool-subagent',子智能体工具,{'provider':'spawn','toolName':'subagent'}),
            ('timeout-policy',超时策略,None),
            ('spill-local',溢出_本地,None),
            ('spill-policy',溢出策略,{}),
            ('tool-todo',工具_待办,{'allowParallelInProgress':True}),
            ('repeat-tool-reminder',重复工具提醒,{}),
            ('web',web,{'searchProvider':'deepseek-search-api','fetchProvider':'http'}),
            ('web-search-deepseek',web搜索_deepseek,{}),
            ('web-deepseek-api',web_deepseek_api,{}),
            ('web-fetch-http',http请求,{}),
            ('tool-web',工具_web,{}),
            ('mcp-resources',mcp资源,None),
            #六、审批与凭据
            ('approval',用户审批,{}),
            ('permission',权限预设,{}),
            ('credentials',本地凭据,{'dshHome':主目录}),
            ('deepseek-account',deepseek账号,None),
        ]
