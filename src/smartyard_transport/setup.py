from glob import glob
from setuptools import setup
setup(
    name='smartyard_transport', version='1.0.0',
    packages=['smartyard_transport'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/smartyard_transport']),
        ('share/smartyard_transport', ['package.xml']),
        ('share/smartyard_transport/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'], zip_safe=True,
    maintainer='DAIXINDONG', maintainer_email='student@example.com',
    description='Smartyard steel plate transport simulation', license='MIT',
    entry_points={'console_scripts': [
        'yard_manager = smartyard_transport.yard_manager:main',
        'yard_monitor = smartyard_transport.yard_monitor:main',
        'check_client = smartyard_transport.check_client:main',
        'move_client = smartyard_transport.move_client:main',
    ]},
)
