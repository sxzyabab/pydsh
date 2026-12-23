'官方连接器清单与安装规格。列表顺序就是界面上的显示顺序'
from __future__ import annotations
from dataclasses import dataclass as 数据类

__all__=['目录条目','官方连接器清单','安装规格']

@数据类(frozen=True)
class 目录条目:
    '一个官方连接器：字典键、npm 包名、标题与简介'
    标识:str
    包名:str
    标题:str
    简介:str

官方连接器清单=(
    目录条目(
        'feishu','@deepseek-ai/dsh-feishu','飞书',
        '在对话中使用飞书文档、消息及其他已授权的功能。',
    ),
    目录条目(
        'wecom','@deepseek-ai/dsh-wecom','企业微信',
        '在对话中使用企业微信的文档、日程、会议、待办和消息。',
    ),
    目录条目(
        'dingtalk','@deepseek-ai/dsh-dingtalk','钉钉',
        '在对话中使用钉钉的日程、待办、文档、AI 表格、群聊和通讯录。',
    ),
    目录条目(
        'tencent-meeting','@deepseek-ai/dsh-tencent-meeting','腾讯会议',
        '在对话中使用腾讯会议的会议、录制、纪要和会议报告。',
    ),
    目录条目(
        'notion','@deepseek-ai/dsh-notion','Notion',
        '在对话中使用 Notion 页面、数据库及其他已授权的内容。',
    ),
    目录条目(
        'tencent-docs','@deepseek-ai/dsh-tencent-docs','腾讯文档',
        '在对话中使用你有权限的腾讯文档内容。',
    ),
    目录条目(
        'linear','@deepseek-ai/dsh-linear','Linear',
        '在对话中使用 Linear 的议题、项目与评论。',
    ),
)

def 安装规格(条目:目录条目,版本:object)->str:
    '按当前 DSH 版本拼安装规格。没有版本时交空串，界面上就没有安装钮'
    if 版本 is None:
        return ''
    return 条目.包名+'@'+版本
