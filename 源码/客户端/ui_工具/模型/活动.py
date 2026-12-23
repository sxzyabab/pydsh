'程序调用的活动分组。子调用属于同一活动时，程序行按那个活动命名'
from __future__ import annotations
from ...ui_基础界面组件 import icons

__all__=['活动工具','活动标题','活动图标']

#活动到界面标题。键是活动名，值是用户看得懂的短语
活动标题={
    'read':'读取文件',
    'search':'搜索',
    'edit':'编辑文件',
    'commands':'运行命令',
    'web':'网页',
    'agents':'子智能体',
    'plan':'计划',
    'questions':'提问',
    'tasks':'任务',
    'sessions':'会话',
    'computer':'操作电脑',
    'browser':'浏览器',
    'messages':'消息',
    'skills':'技能',
    'deliverables':'产出',
    'plugins':'插件',
    'workflows':'工作流',
}

#活动到前导图标。一个活动一颗有代表性的字形
活动图标={
    'read':icons.具名图标.浏览16,
    'search':icons.具名图标.检索16,
    'edit':icons.具名图标.编辑16,
    'commands':icons.具名图标.接口14,
    'web':icons.具名图标.地球14,
    'agents':icons.具名图标.用户16,
    'plan':icons.具名图标.清单14,
    'questions':icons.具名图标.提问14,
    'tasks':icons.具名图标.清单14,
    'sessions':icons.具名图标.检索16,
    'computer':icons.具名图标.代码16,
    'browser':icons.具名图标.代码16,
    'messages':icons.具名图标.星闪16,
    'skills':icons.具名图标.技能16,
    'deliverables':icons.具名图标.清单14,
    'plugins':icons.具名图标.Cordis插件14,
    'workflows':icons.具名图标.分支16,
}

#工具名到活动。缺席的工具没有活动，程序行退成通用行
工具活动表={
    'read':'read',
    'read_image':'read',
    'grep':'search',
    'glob':'search',
    'lsp':'search',
    'write':'edit',
    'edit':'edit',
    'apply_patch':'edit',
    'str_replace_editor':'edit',
    'document_render':'edit',
    'document_convert':'edit',
    'document_recalculate':'edit',
    'office_render':'edit',
    'office_convert':'edit',
    'office_recalculate':'edit',
    'bash':'commands',
    'pwsh':'commands',
    'exec_command':'commands',
    'write_stdin':'commands',
    'terminal_open':'commands',
    'terminal_read':'commands',
    'terminal_send':'commands',
    'terminal_list':'commands',
    'terminal_signal':'commands',
    'terminal_close':'commands',
    'run_code':'commands',
    'cua_run_code':'commands',
    'web_search':'web',
    'web_fetch':'web',
    'subagent':'agents',
    'list_subagent_models':'agents',
    'list_agents':'agents',
    'send_message':'agents',
    'session_send_message':'agents',
    'interrupt_agent':'agents',
    'wait_agent':'agents',
    'spawn_teammate':'agents',
    'todo_write':'plan',
    'create_goal':'plan',
    'get_goal':'plan',
    'update_goal':'plan',
    'team_task_create':'plan',
    'team_task_get':'plan',
    'team_task_update':'plan',
    'team_task_list':'plan',
    'timeline_pull':'plan',
    'timeline_read':'plan',
    'timeline_reply':'plan',
    'timeline_tasks':'plan',
    'timeline_tree':'plan',
    'ask_user_question':'questions',
    'schedule_create':'tasks',
    'schedule_list':'tasks',
    'schedule_view':'tasks',
    'schedule_edit':'tasks',
    'schedule_delete':'tasks',
    'schedule_update':'tasks',
    'job_list':'tasks',
    'job_output':'tasks',
    'job_kill':'tasks',
    'session_event_read':'sessions',
    'session_event_search':'sessions',
    'session_event_trace':'sessions',
    'session_search':'sessions',
    'session_trace':'sessions',
    'list_session':'sessions',
    'list_workspace':'sessions',
    'cua':'computer',
    'skill':'skills',
    'present':'deliverables',
    'plugin_manager':'plugins',
    'cordis_define':'plugins',
    'cordis_run':'plugins',
    'cordis_stop':'plugins',
    'cordis_undefine':'plugins',
    'cordis_inspect':'plugins',
    'cordis_inspect_list':'plugins',
    'cordis_inspect_query':'plugins',
    'cordis_inspect_self':'plugins',
    'cordis_package_inspect':'plugins',
    'cordis_runtime_inspect':'plugins',
    'workflow':'workflows',
    'ralph':'workflows',
}

子智能体前缀='subagent_'
智能体活动='agents'


class 活动工具:
    '工具名到活动分组的判定'

    @staticmethod
    def 所属活动(工具名:object)->str|None:
        '这个工具属于哪个活动。每个子智能体预设各自注册 subagent_<预设>'
        if 工具名 in 工具活动表:
            return 工具活动表[工具名]
        if type(工具名) is str and 工具名.startswith(子智能体前缀):
            return 智能体活动
        return None

    @classmethod
    def 共同活动(类,子调用列:tuple)->str|None:
        '''这组子调用共有的那一个活动。

        有一个不属于任何活动、或分属两个活动时给 None，程序行改用通用标题。'''
        共同=None
        for 子调用 in 子调用列:
            活动=类.所属活动(子调用.工具名)
            if 活动 is None:
                return None
            if 共同 is not None and 活动!=共同:
                return None
            共同=活动
        return 共同
