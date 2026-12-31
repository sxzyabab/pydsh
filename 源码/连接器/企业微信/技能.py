'打包的企业微信入口技能与上游指南钉'
lazy from ...连接器.上游技能 import 上游技能集
lazy import os

__all__=['入口路径','企业微信技能集']

入口路径=os.path.join(os.path.dirname(__file__),'技能','wecom','SKILL.md')

企业微信技能集=上游技能集(
    'WecomTeam/wecom-cli',
    '4c74ff28838d8fba267eaab5179d9d56f9ca61ae',
    'skills',
    (),
    'LICENSE',
    1754686,
    'c75045cc5297d5886c8a7ff01c993a782e50cbd4aa6f6559394b695157d52e10',
)
