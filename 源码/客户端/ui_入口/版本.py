'客户端版本：部署时由服务端给出的唯一来源'
import os#部署环境

__all__=['客户端版本']

版本变量名='DSH_CLIENT_VERSION'


def 客户端版本():
    '部署给出的客户端版本，带提交后缀。没配置就是 None'
    版本=os.environ.get(版本变量名)
    if 版本 is None or 版本=='':
        return None
    if 'DSH_CLIENT_COMMIT_HASH' in os.environ:
        版本=版本+'-'+os.environ['DSH_CLIENT_COMMIT_HASH']
    if os.environ.get('DSH_CLIENT_GIT_DIRTY')=='true':
        版本=版本+'-dirty'
    return 版本
