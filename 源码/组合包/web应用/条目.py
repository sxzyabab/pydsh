'网页应用的行表：web 专属宿主行加浏览器界面行，基础行来自嵌入式'
from __future__ import annotations
from ...依赖.cordis import 取入口

__all__=['网页条目表']


class 界面入口:
    '浏览器插件的入口位置：客户端子模块优先，退回包根'
    @staticmethod
    def 取(包:object)->object:
        '界面入口在 客户端插件.py。没有就退回包根，兼容只有界面半的包'
        界面=getattr(包,'客户端插件',None)
        if 界面 is not None and 取入口(界面) is not None:
            return 界面
        return 包


class 网页条目表:
    'web 应用的两层条目：宿主侧服务与浏览器界面。条目表按依赖序排列'
    @staticmethod
    def 宿主(主目录:str,工作根:str,监听配置:dict,网页应用行配置:dict|None=None)->list:
        '宿主层：监听器、web-app，再接嵌入式基础行与 web 专属行'
        from ..嵌入式 import 基础条目
        from .应用 import 网页应用插件
        from ...宿主.web服务器 import 网页服务器
        from ...客户端 import 文件上传 as 文件上传包
        from ...文件产出 import 工作区变更
        from ...交互 import 操作卡片
        from ...上下文 import 会话引用,文件引用_本地
        from ...反馈 import 消息反馈,命令_反馈
        from ...宿主.目录选择器_浏览器 import 浏览目录选择器
        from ...宿主.设备中心 import 设备中心
        from ...客户端 import 远程连接 as 远程连接包
        from ...api import 会话控制器,终端控制器,后台任务控制器,设置控制器,工作区文件,远程访问,网关
        from ...类型化远程调用 import 注册表 as 类型化远程调用注册表
        from ...会话检索 import 会话日志导出
        from ...拓展 import cordis服务端
        from ...实验 import (
            客户端ui_思考翻译,时间线,
            claude代码_模组,机器翻译,代码托管,代码托管_会话,客户端ui_代码托管,
        )
        from ...账号.deepseek会话导入 import 服务 as deepseek会话导入服务

        条目=[
            #零、网页监听与 web-app。其它包都等这两条提供的服务
            ('webserver',网页服务器,监听配置),
            ('web-app',网页应用插件,网页应用行配置),
        ]
        条目.extend(基础条目(主目录,工作根))
        条目.extend([
            #七、网页专属的宿主侧服务。界面直接读它们，不经过线路协议
            ('file-uploads',文件上传包,None),#宿主服务 fileUploads
            ('file-upload',文件上传包.运行时.文件上传运行时,None),#浏览器服务 fileUpload
            ('workspace-changes',工作区变更,{}),
            ('message-feedback',消息反馈,{'maxNoteBytes':8192}),
            ('command-feedback',命令_反馈,None),
            ('session-reference',会话引用,None),
            ('file-reference',文件引用_本地,None),
            ('directory-picker',浏览目录选择器,{}),
            ('remote-connection',远程连接包,None),#remoteConnection
            ('remote-access',远程访问,None),
            ('typert',类型化远程调用注册表,None),
            ('typert-gateway',网关,{}),
            ('session-controller',会话控制器,{}),
            ('terminal-controller',终端控制器,None),
            ('job-controller',后台任务控制器,None),
            ('settings-controller',设置控制器,None),
            ('workspace-files',工作区文件,None),
            ('session-log-export',会话日志导出,None),#命令、路由与下载状态；界面在 客户端插件
            ('device-hub',设备中心,None),#宿主服务 deviceHub；设备信息卡的目录来源
            #八、实验与拓展组的宿主侧
            ('translator',机器翻译,None),
            ('cordis-host-runner',cordis服务端,None),
            ('action-cards',操作卡片,None),
            ('cot-translation',客户端ui_思考翻译,None),
            ('timeline',时间线,None),
            ('claude-code-mods',claude代码_模组,None),
            ('deepseek-chat-import',deepseek会话导入服务,None),
            ('forge',代码托管,None),
            ('forge-session',代码托管_会话,None),
            ('forge-panel',客户端ui_代码托管,None),
        ])
        return 条目

    @staticmethod
    def 界面()->list:
        '界面层：按依赖序给出浏览器插件。入口位置由 界面入口.取 逐包判定'
        from ...客户端 import (
            资源,快捷键,ui_主题,ui_渲染器,ui_布局,ui_侧边栏,ui_侧边栏_右侧,
            ui_侧边栏_文件,ui_侧边栏_文档预览,ui_侧边栏_浏览器,ui_侧边栏_终端,
            ui_右键菜单,ui_命令,ui_输入触发,
            ui_会话,ui_对话,ui_聊天,ui_会话面板,ui_工具,ui_轨迹,ui_审批,ui_计划,ui_目标,
            ui_任务,ui_技能,ui_引用,ui_子智能体,ui_子智能体设置,ui_工作区,
            ui_工作流运行,ui_文件产出,
            ui_文件夹选择器_浏览器,ui_日程,ui_智能体循环设置,
            ui_模型设置,ui_模型选择,ui_权限预设,ui_消息反馈,ui_用户提问,
            ui_密钥掩码,ui_设置,ui_通用设置,
            ui_会话日志设置,ui_web搜索设置,ui_命令设置,
            ui_在应用中打开,ui_附件,ui_入口定制,ui_品牌官方,ui_快捷键,
            ui_会话状态,ui_文件拖拽,ui_文件动作,ui_账号通知,ui_连接器账号,ui_创建推荐,
            脚本域,脚本域_iframe,
            ui_智能体团队,ui_设备信息,
        )
        from ...会话 import 消息引用
        from ...会话检索 import 会话日志导出
        from ...拓展 import ui_cordis
        from ...客户端 import ui_操作卡片
        from ...实验 import (
            客户端ui_会话统计,
            客户端ui_思考翻译,客户端ui_claude代码_模组,客户端ui_代码托管,
            会话检查器,时间线,
        )
        from ...账号 import deepseek会话导入 as deepseek会话导入包
        return [
            #一、基础
            ('ui-renderer',界面入口.取(ui_渲染器),None),
            ('script-realm',界面入口.取(脚本域),None),#提供 scriptRealms；不隔离就不建环境
            ('script-realm-iframe',界面入口.取(脚本域_iframe),None),
            ('shortcuts',界面入口.取(快捷键),None),#客户端子模块才构造快捷键服务
            ('ui-theme',界面入口.取(ui_主题),None),
            ('resources',界面入口.取(资源),None),
            #二、外壳
            ('ui-layout',界面入口.取(ui_布局),None),
            ('ui-shortcuts',界面入口.取(ui_快捷键),None),
            ('ui-session',界面入口.取(ui_会话),None),
            ('ui-session-status',界面入口.取(ui_会话状态),None),
            ('ui-conversation',界面入口.取(ui_对话),None),
            ('ui-sidebar',界面入口.取(ui_侧边栏),None),
            ('ui-sidebar-right',界面入口.取(ui_侧边栏_右侧),None),
            #三、会话主体
            ('ui-chat',界面入口.取(ui_聊天),None),
            ('ui-session-panel',界面入口.取(ui_会话面板),None),
            ('ui-tool',界面入口.取(ui_工具),None),
            ('ui-trajectory',界面入口.取(ui_轨迹),None),
            ('ui-approval',界面入口.取(ui_审批),None),
            ('ui-input-trigger',界面入口.取(ui_输入触发),None),
            ('ui-commands',界面入口.取(ui_命令),None),
            ('ui-plan',界面入口.取(ui_计划),None),
            ('ui-goal',界面入口.取(ui_目标),None),
            ('ui-jobs',界面入口.取(ui_任务),None),
            ('ui-skill',界面入口.取(ui_技能),None),
            ('ui-reference',界面入口.取(ui_引用),None),
            ('ui-agent-team',界面入口.取(ui_智能体团队),None),
            ('ui-subagent',界面入口.取(ui_子智能体),None),
            ('ui-model-selection',界面入口.取(ui_模型选择),None),
            ('ui-permission',界面入口.取(ui_权限预设),None),
            ('ui-message-feedback',界面入口.取(ui_消息反馈),None),
            ('ui-user-questions',界面入口.取(ui_用户提问),None),
            ('ui-secret-mask',界面入口.取(ui_密钥掩码),None),
            ('ui-workflow-run',界面入口.取(ui_工作流运行),None),
            ('ui-deliverables',界面入口.取(ui_文件产出),None),
            ('ui-attachment',界面入口.取(ui_附件),None),
            ('ui-file-drag',界面入口.取(ui_文件拖拽),None),
            ('ui-schedule',界面入口.取(ui_日程),None),
            #四、侧栏页签
            ('ui-sidebar-files',界面入口.取(ui_侧边栏_文件),None),
            ('ui-sidebar-documentpreview',界面入口.取(ui_侧边栏_文档预览),None),
            ('ui-sidebar-browser',界面入口.取(ui_侧边栏_浏览器),None),
            ('ui-sidebar-terminal',界面入口.取(ui_侧边栏_终端),None),
            #五、设置
            ('ui-settings',界面入口.取(ui_设置),None),
            ('ui-settings-general',界面入口.取(ui_通用设置),None),
            ('ui-device-info',界面入口.取(ui_设备信息),None),#设置通用区的设备卡；目录由宿主行 device-hub 提供
            ('ui-settings-models',界面入口.取(ui_模型设置),None),
            ('ui-settings-session-log',界面入口.取(ui_会话日志设置),None),
            ('ui-settings-agent-loop',界面入口.取(ui_智能体循环设置),None),
            ('ui-settings-subagent',界面入口.取(ui_子智能体设置),None),
            ('ui-settings-web-search',界面入口.取(ui_web搜索设置),None),
            ('ui-settings-shell',界面入口.取(ui_命令设置),None),
            ('ui-connector-account',界面入口.取(ui_连接器账号),None),
            ('ui-account-notifications',界面入口.取(ui_账号通知),None),#账号通知轮询间隔配置，本树没有通知读取与上报服务
            #六、外围
            ('ui-workspace',界面入口.取(ui_工作区),None),
            ('ui-directory-picker-browse',界面入口.取(ui_文件夹选择器_浏览器),None),
            ('ui-context-menu',界面入口.取(ui_右键菜单),None),
            ('ui-file-actions',界面入口.取(ui_文件动作),None),
            ('ui-open-in-app',界面入口.取(ui_在应用中打开),None),
            ('ui-entry-customization',界面入口.取(ui_入口定制),None),
            ('ui-brand-official',界面入口.取(ui_品牌官方),None),
            #七、其它组带来的界面
            ('message-quotes',界面入口.取(消息引用),None),
            ('session-log-download',界面入口.取(会话日志导出),None),
            ('ui-cordis',界面入口.取(ui_cordis),None),
            ('ui-stats',界面入口.取(客户端ui_会话统计),None),
            ('ui-action-cards',界面入口.取(ui_操作卡片),None),
            ('client-ui-creation-recommendations',界面入口.取(ui_创建推荐),None),#答案下方的创建推荐卡
            ('cot-translation-ui',界面入口.取(客户端ui_思考翻译),None),#宿主服务由宿主行提供
            ('ui-claude-code-mods',界面入口.取(客户端ui_claude代码_模组),None),
            ('ui-forge',界面入口.取(客户端ui_代码托管),None),
            ('timeline-ui',界面入口.取(时间线),None),#侧栏页签、任务坞、回执卡与插件设置
            ('session-inspector',界面入口.取(会话检查器),None),
            ('deepseek-chat-import-ui',界面入口.取(deepseek会话导入包),None),
        ]
