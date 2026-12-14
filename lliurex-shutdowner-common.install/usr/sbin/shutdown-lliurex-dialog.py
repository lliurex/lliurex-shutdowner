#! /usr/bin/python3
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QUrl, QObject, Slot, Signal, Property,QTimer
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtGui import QIcon

import os
import sys
import subprocess
import gettext
import xmlrpc.client as n4dclient
import ssl
import shutil
gettext.textdomain("lliurex-shutdowner-common")
_=gettext.gettext


class Bridge(QObject):

	timeRemainingChanged=Signal()

	def __init__(self,wait_time):

		QObject.__init__(self)
		self.indicatorColor = "#3daee9"
		self.countdown = int(wait_time)*60
		self.currentCounter = 0
		self.blockDestroy = True
		self.countdownTimer = QTimer(None)
		self.countdownTimer.timeout.connect(self.updateCountDown)

		if wait_time == "2":
			self._timeRemaining={"time":"02:00","color":self.indicatorColor}
		else:
			self._timeRemaining={"time":"01:00","color":self.indicatorColor}

		self._clearCache()
		self._checkFlavour()
		self._initValues()


	#def __init__

	@Property(dict,notify=timeRemainingChanged)
	def timeRemaining(self):

		return self._timeRemaining

	#def timeRemaining	

	@timeRemaining.setter
	def timeRemaining(self,timeRemaining):

		self._timeRemaining = timeRemaining
		self.timeRemainingChanged.emit()	

	#def timeRemaining

	@Property(dict,constant=True)
	def translateMsg(self):

		return self._translateMsg

	#def translateMsg

	@Property(bool,constant=True)
	def visibleCancelBtn(self):

		return self._visibleCancelBtn

	#def visibleCancelBtn

	def _clearCache(self):

		clear = False
		userHome = os.path.expanduser("~")
		versionFile = os.path.join(userHome,".config/lliurex-shutdowner.conf")
		cachePath1 = os.path.join(userHome,".cache/lliurex-shutdowner")
		cachePath2 = os.path.join(userHome,".cache/lliurex-shutdowner-gui.py")
		cachePath3 = os.path.join(userHome,".cache/shutdown-lliurex-dialog.py")

		installedVersion = self._getPackageVersion()

		if not os.path.exists(versionFile):
			with open(versionFile,'w') as fd:
				fd.write(installedVersion)

			clear = True

		else:
			with open(versionFile,'r') as fd:
				fileVersion = fd.readline()

			if fileVersion != installedVersion:
				with open(versionFile,'w') as fd:
					fd.write(installedVersion)
				clear = True
		
		if clear:
			if os.path.exists(cachePath1):
				shutil.rmtree(cachePath1)
			if os.path.exists(cachePath2):
				shutil.rmtree(cachePath2)
			if os.path.exists(cachePath3):
				shutil.rmtree(cachePath3)

	#def _clearCache

	def _getPackageVersion(self):

		packageVersionFile = "/var/lib/lliurex-shutdowner/version"
		pkgVersion = ""

		if os.path.exists(packageVersionFile):
			with open(packageVersionFile,'r') as fd:
				pkgVersion=fd.readline()

		return pkgVersion

	#def _getPackageVersion

	def _checkFlavour(self):

		self.isAdiClient = False

		try:
			result = subprocess.run(
				['lliurex-version', '-v'],
				stdout=subprocess.PIPE,
				stderr=subprocess.PIPE,
				text=True,
				check=True
			)

			flavours = [x.strip() for x in result.stdout.split(',') if x.strip()]

			if not any('adi' in item or 'pro' in item for item in flavours):
				self.isAdiClient = any('alu' in item for item in flavours)

		except (subprocess.CalledProcessError, FileNotFoundError) as e:
			print(f"[shutdown-lliurex-dialog]: Error checking LliureX version: {e}")


	#def _checkFlavour

	def _initValues(self):
		
		visibleBtn = self._showCancelBtn()

		if visibleBtn:
			try:
				context = ssl._create_unverified_context()
				self.client = n4dclient.ServerProxy('https://localhost:9779',context=context,allow_none=True)
			except:
				pass

		warningMsg = _("System will shutdown in a few seconds. Please, save your files")
		cancelBtnMsg = _("Cancel shutdown")

		self._translateMsg = {"msg":warningMsg,"btnMsg":cancelBtnMsg}
		self._visibleCancelBtn = visibleBtn
		self.countdownTimer.start(1000)
	
	#def _init_values

	def _showCancelBtn(self):

		if self.isAdiClient:
			 return False
	
		return True	
	
	#def _showCancelBtn
	
	def updateCountDown(self):

		self.currentCounter += 1
		count = self.countdown-self.currentCounter

		if count >= 0:
			mins,secs = divmod(count,60)

			if count <= 10:
				self.indicatorColor = "#ff0000"

			self.timeRemaining = {"time":f"{mins:02d}:{secs:02d}","color":self.indicatorColor}

			self.blockDestroy = False
		else:
			self.countdownTimer.stop()
			self.blockDestroy = True

	#def updateCountDown

	@Slot()
	def cancelClicked(self):

		self.countdownTimer.stop()
		try:
			ret = self.client.cancel_shutdown('','ShutdownerManager')
		except:
			pass

		QApplication.quit()

	#def cancelClicked

	@Slot(bool,result=bool)
	def closed(self,state):
		
		return self.blockDestroy	

	#def closed	
	
if __name__=="__main__":

	app = QApplication()
	app.setDesktopFileName("lliurex-shutdowner")
	engine = QQmlApplicationEngine()
	engine.clearComponentCache()
	context = engine.rootContext()
	bridge = Bridge(sys.argv[1])
	context.setContextProperty("bridge", bridge)

	url = QUrl("/usr/share/lliurex-shutdowner/rsrc/shutdowner-lliurex-dialog.qml")


	engine.load(url)
	if not engine.rootObjects():
		sys.exit(-1)

	engine.quit.connect(app.quit)
	ret = app.exec()
	del engine
	del app
	sys.exit(ret)
