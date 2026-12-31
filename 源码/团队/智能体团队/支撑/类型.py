from __future__ import annotations

__all__=[
    '团队标识工具',
    '团队任务状态','团队任务动作',
]

团队任务状态=('pending','in_progress','completed','deleted')

团队任务动作=(
    'claim','release','edit','set_dependencies',
    'complete','reopen','reassign','delete',
)

class 团队标识工具:
    'Team 标识与任务标识的烙印'

    @staticmethod
    def 团队标识(标识:str)->str:
        '把根会话身份烙成隐式 Team 身份'
        return 标识

    @staticmethod
    def 团队任务标识(标识:str)->str:
        '烙印已校验的任务 id'
        return 标识
