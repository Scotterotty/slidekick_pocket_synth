package app.slidekick;

import android.Manifest;
import android.app.Activity;
import android.content.ContentValues;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebSettings;
import android.webkit.WebView;

import java.io.IOException;
import java.io.OutputStream;

/** Shows the synth, which ships inside the app as assets, in a full-screen WebView. */
public class MainActivity extends Activity {
    private static final int INK = 0xFF15111D;
    private static final int ASK_MIC = 1;
    private static final int PICK_SOUND = 2;

    private WebView web;
    private PermissionRequest waitingForMic;
    private ValueCallback<Uri[]> waitingForFile;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);   // an instrument shouldn't dim mid-song

        web = new WebView(this);
        web.setBackgroundColor(INK);
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);

        WebSettings settings = web.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);                    // saved patterns, chain and settings
        settings.setMediaPlaybackRequiresUserGesture(false);    // sound
        settings.setTextZoom(100);                              // keep the layout fixed whatever the system font size

        web.setWebChromeClient(new WebChromeClient() {
            /** The page asked for the microphone (the Sample button): pass the question on to Android. */
            @Override
            public void onPermissionRequest(PermissionRequest request) {
                boolean wantsMic = false;
                for (String resource : request.getResources()) {
                    if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resource)) wantsMic = true;
                }
                if (!wantsMic) {
                    request.deny();
                    return;
                }
                if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) {
                    request.grant(new String[] {PermissionRequest.RESOURCE_AUDIO_CAPTURE});
                    return;
                }
                if (waitingForMic != null) waitingForMic.deny();
                waitingForMic = request;
                requestPermissions(new String[] {Manifest.permission.RECORD_AUDIO}, ASK_MIC);
            }

            @Override
            public void onPermissionRequestCanceled(PermissionRequest request) {
                if (request == waitingForMic) waitingForMic = null;
            }

            /** The page's Load button: let the person pick a sound file. */
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (waitingForFile != null) waitingForFile.onReceiveValue(null);
                waitingForFile = callback;
                Intent pick = new Intent(Intent.ACTION_GET_CONTENT);
                pick.addCategory(Intent.CATEGORY_OPENABLE);
                pick.setType("audio/*");
                try {
                    startActivityForResult(Intent.createChooser(pick, "Choose a sound"), PICK_SOUND);
                } catch (RuntimeException noPicker) {
                    waitingForFile = null;
                    callback.onReceiveValue(null);
                }
                return true;
            }
        });

        // the page is our own bundled file, the only thing this WebView ever loads
        web.addJavascriptInterface(new SongFiles(), "SlidekickFiles");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    /** Saves a finished song to Downloads (Android 10 and later), in pieces sent by the page, and shares it. */
    private class SongFiles {
        private OutputStream out;
        private Uri writing;
        private Uri saved;

        @JavascriptInterface
        public synchronized boolean begin(String name) {
            if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) return false;
            discard();
            ContentValues values = new ContentValues();
            values.put(MediaStore.Downloads.DISPLAY_NAME, name.replaceAll("[^A-Za-z0-9 ._-]", ""));
            values.put(MediaStore.Downloads.MIME_TYPE, "audio/x-wav");
            values.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
            values.put(MediaStore.Downloads.IS_PENDING, 1);
            try {
                writing = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (writing == null) return false;
                out = getContentResolver().openOutputStream(writing);
                return out != null;
            } catch (IOException | RuntimeException failed) {
                discard();
                return false;
            }
        }

        @JavascriptInterface
        public synchronized boolean chunk(String base64) {
            if (out == null) return false;
            try {
                out.write(Base64.decode(base64, Base64.DEFAULT));
                return true;
            } catch (IOException | RuntimeException failed) {
                discard();
                return false;
            }
        }

        @JavascriptInterface
        public synchronized boolean finish() {
            if (out == null || writing == null) return false;
            try {
                out.close();
                ContentValues values = new ContentValues();
                values.put(MediaStore.Downloads.IS_PENDING, 0);
                getContentResolver().update(writing, values, null, null);
                saved = writing;
                out = null;
                writing = null;
                return true;
            } catch (IOException | RuntimeException failed) {
                discard();
                return false;
            }
        }

        @JavascriptInterface
        public synchronized void share() {
            if (saved == null) return;
            Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("audio/x-wav");
            send.putExtra(Intent.EXTRA_STREAM, saved);
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivity(Intent.createChooser(send, "Share your song"));
        }

        /** Removes a half-written file. */
        private void discard() {
            try {
                if (out != null) out.close();
            } catch (IOException ignored) {
                // the file is deleted below anyway
            }
            if (writing != null) getContentResolver().delete(writing, null, null);
            out = null;
            writing = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] grantResults) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults);
        if (requestCode != ASK_MIC || waitingForMic == null) return;
        PermissionRequest request = waitingForMic;
        waitingForMic = null;
        if (grantResults.length > 0 && grantResults[0] == PackageManager.PERMISSION_GRANTED) {
            request.grant(new String[] {PermissionRequest.RESOURCE_AUDIO_CAPTURE});
        } else {
            request.deny();
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != PICK_SOUND || waitingForFile == null) return;
        ValueCallback<Uri[]> callback = waitingForFile;
        waitingForFile = null;
        callback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(resultCode, data));
    }

    @Override
    protected void onPause() {
        super.onPause();
        if (web != null) web.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.destroy();
            web = null;
        }
        super.onDestroy();
    }
}
