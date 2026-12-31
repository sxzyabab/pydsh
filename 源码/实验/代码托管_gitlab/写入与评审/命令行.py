'glab 运行器的失败类型、会改宿主的环境变量，以及标准输出末尾换行处理'
from __future__ import annotations

__all__=['命令不可用错误','命令超时错误','命令输出超限错误','命令输出工具','重定向变量']

重定向变量=(
    'GITLAB_HOST','GITLAB_URI','GL_HOST','GITLAB_API_HOST','GITLAB_REPO','GITLAB_GROUP','GITLAB_HEAD_REPO',
    'GLAB_REMOTE_ALIAS','GIT_REMOTE_URL_VAR','GIT_REMOTE_ALIAS','REMOTE_ALIAS','REMOTE_NICKNAME','GIT_REMOTE_NICKNAME',
    'GLAB_ENABLE_CI_AUTOLOGIN','GITLAB_CI',
)

class 命令不可用错误(Exception):
    'glab 可执行文件无法启动，例如没有安装'

class 命令超时错误(Exception):
    '一次调用超过 timeoutMs。进程已被杀掉'

class 命令输出超限错误(Exception):
    '一路输出超过 maxOutputBytes。进程已被杀掉'

class 命令输出工具:
    '命令标准输出与标准错误的末尾换行处理'
    @staticmethod
    def 去掉末尾换行(文本:str)->str:
        '去掉末尾一个换行'
        if 文本.endswith('\n'):
            文本=文本[:-1]
        if 文本.endswith('\r'):
            文本=文本[:-1]
        return 文本
