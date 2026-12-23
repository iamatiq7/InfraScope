import logging
import ssl
from pyVim.connect import Disconnect, SmartConnect
from pyVmomi import vim
from .config import VCenterConfig

log = logging.getLogger(__name__)

class VCenterError(Exception):
    """Safe to show: messages never contain credentials or raw SDK text."""
class VCenterAuthError(VCenterError): pass
class VCenterTimeoutError(VCenterError): pass

def translate(exc: Exception) -> VCenterError:
    if isinstance(exc, vim.fault.InvalidLogin):
        return VCenterAuthError("vCenter rejected the username or password.")
    if isinstance(exc, vim.fault.NoPermission):
        return VCenterAuthError("The account lacks permission to read this data.")
    if isinstance(exc, TimeoutError):
        return VCenterTimeoutError("vCenter did not respond within the timeout.")
    if isinstance(exc, ssl.SSLError):
        return VCenterError("TLS verification failed. Check the hostname and VCENTER_CA_FILE.")
    if isinstance(exc, OSError):
        return VCenterError("Could not reach vCenter. Check the hostname, port and network.")
    return VCenterError(f"vCenter request failed ({type(exc).__name__}).")

class VCenterConnector:
    def __init__(self, config: VCenterConfig):
        self.config = config
        self._si = None

    def _ssl_context(self) -> ssl.SSLContext:
        # Always pass a context: pyVmomi otherwise skips verification for localhost.
        context = ssl.create_default_context(cafile=self.config.ca_file)
        if not self.config.verify_tls:
            log.warning("TLS certificate verification is DISABLED.")
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
        return context

    def connect(self) -> "VCenterConnector":
        if self._si is None:
            c = self.config
            try:
                self._si = SmartConnect(host=c.host, port=c.port, user=c.username, pwd=c.password,
                                        sslContext=self._ssl_context(), httpConnectionTimeout=c.timeout)
            except Exception as exc:
                raise translate(exc) from None
            log.info("Connected to vCenter.")
        return self

    @property
    def content(self):
        if self._si is None:
            raise VCenterError("Not connected.")
        try:
            return self._si.RetrieveContent()
        except Exception as exc:
            raise translate(exc) from None

    def test_connection(self) -> dict:
        """Log in, read product information, then log out."""
        with self:
            about = self.content.about
            return {"name": about.fullName, "version": about.version, "build": about.build,
                    "instance_uuid": about.instanceUuid}

    def disconnect(self) -> None:
        si, self._si = self._si, None
        if si is not None:
            try:
                Disconnect(si)
            except Exception as exc:  # must not hide an earlier error
                log.warning("Disconnect failed (%s).", type(exc).__name__)

    def __enter__(self):
        return self.connect()

    def __exit__(self, *exc_info):
        self.disconnect()
