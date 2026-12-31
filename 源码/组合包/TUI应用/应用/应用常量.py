'TUI 应用的常量、面板表与页脚提示'
from __future__ import annotations
from ..组件.面板.文件 import 文件面板
from ..组件.面板.任务 import 任务面板
from ..组件.面板.子智能体 import 子智能体面板
from ..组件.面板.计划 import 计划面板
from ..组件.面板.目标 import 目标面板
from ..组件.面板.统计 import 统计面板
from ..组件.面板.轨迹 import 轨迹面板
from ..组件.面板.变更 import 变更面板

__all__=['面板类表','面板名表','页脚提示工具','轮询秒','会话列表间隔','响铃间隔','最大重绘间隔']

面板类表=(文件面板,任务面板,子智能体面板,计划面板,目标面板,统计面板,轨迹面板,变更面板)

面板名表=tuple(面板类.名 for 面板类 in 面板类表)

轮询秒=0.04
会话列表间隔=2.0
响铃间隔=60.0
最大重绘间隔=1.0#外部计时只到秒

class 页脚提示工具:
    '按焦点取页脚该显示的键位提示'
    提示表={
        '撰写器':'Enter 发送 · Alt+Enter 换行 · Tab 转录 · Ctrl+B/J 左右栏 · Ctrl+X 复制错误 · F1 键位 · Ctrl+Q 退出',
        '转录':'↑↓ 滚动 · PgUp/PgDn 翻页 · g/G 顶底 · Ctrl+G 回底 · y 复制 · o 展开工具 · Ctrl+X 复制错误 · Tab 回撰写器',
        '左栏':'j/k 移动 · Enter 打开 · n 新建 · p 置顶 · a 归档 · r 改名 · / 搜索 · Ctrl+X 复制错误 · Tab 右栏 · Ctrl+B 收起',
        '右栏':'Ctrl+N/P 换页 · ↑↓ 选择 · Enter 打开 · 面板内字母键见 F1 · Ctrl+X 复制错误 · Ctrl+J 收起',
    }

    @staticmethod
    def 取(焦点:str)->str:
        '按焦点取提示；不认识的焦点交回空串'
        return 页脚提示工具.提示表.get(焦点,'')
