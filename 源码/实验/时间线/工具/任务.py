'计划、阅读和回复讨论。用户自己的编辑不从这些工具进去'
from __future__ import annotations
lazy from typing import Annotated,NotRequired,TypedDict

__all__=['任务工具','任务补丁']


class 任务补丁(TypedDict):
    '一条任务补丁。weight 在执行时改成 timeShare'
    id:Annotated[str,'这棵树内稳定的任务 ID，1 到 80 个字符。示例：check-save。更新时复用它。']
    parent:NotRequired[Annotated[str|None,'这棵树里的父任务 ID。新的根任务省略它；更新时省略则保持原父任务。用 null 移到根上。']]
    title:NotRequired[Annotated[str,'新任务必填：1 到 120 个字符。更新时可选。']]
    description:NotRequired[Annotated[str,'任务范围，最多 320 个字符。']]
    status:NotRequired[Annotated[str,'叶子状态。pending 表示未开始，paused 表示推迟，blocked 表示等待依赖，retired 表示从计划中移除。分组请省略 status，除非用 subtree: true 一并退役。']]
    done:NotRequired[Annotated[list,'仅叶子。[completed, total]，且 0 ≤ completed ≤ total、total > 0。若省略 status，这会设为 pending、active 或 done。status 为 done 时完成全部单位。']]
    weight:NotRequired[Annotated[float,'同一父任务下的相对工作量，包括顶层任务。分组的 weight 覆盖其全部工作。子任务瓜分这一份额。使用正数，可以是分数。新任务默认为 1。']]
    note:NotRequired[Annotated[str,'简短结果或原因，最多 400 个字符。更新已有任务的 status、done、parent 或 weight，或进入 paused、blocked、retired 时必填。']]
    details:NotRequired[Annotated[str,'用 2 到 4 句自洽的话说明结果、证据、限制和对目标的影响，最多 4000 个字符。']]
    subtree:NotRequired[Annotated[bool,'status 为 retired 时，一并退役全部后代。其他更新请省略。']]


class 任务工具:
    '批量改任务。说明随配置里的写作要求变化，投影时现拼'

    @staticmethod
    def 原文说明()->str:
        '模型可见的基础说明'
        return (
            '修改一棵树里的任务。添加分支时，父任务和子任务放在同一批。'
            '分组的状态和进度由其叶子推导。这一批是原子的，省略的任务和字段保持不变。'
        )
