LOCAL_PATH := vendor/oplus/camera/infiniti

PRODUCT_PACKAGES += \
    android.hardware.graphics.common-V3-ndk.vendor \
    init.oplus.camera.rc \
    init.oplus.camera.system_ext.rc

# libcsextimpl.so (system_ext) DT_NEEDEDs these OPlus AIDL libs. They are
# system_ext_specific, so listing them here installs the copy that cameraserver
# can actually resolve (the vendor copies live in a different linker namespace).
PRODUCT_PACKAGES += \
    vendor.oplus.hardware.performance-V1-ndk \
    vendor.oplus.hardware.sendextcamcmd-V2-ndk

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/permissions/oplus_google_lens_config.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/oplus_google_lens_config.xml \
    $(LOCAL_PATH)/configs/permissions/privapp-permissions-oplus.xml:$(TARGET_COPY_OUT_SYSTEM_EXT)/etc/permissions/privapp-permissions-oplus.xml \
    $(LOCAL_PATH)/configs/sysconfig/hiddenapi-package-oplus-whitelist.xml:$(TARGET_COPY_OUT_SYSTEM)/etc/sysconfig/hiddenapi-package-oplus-whitelist.xml

PRODUCT_PRODUCT_PROPERTIES += \
    oplus.software.camera.10bit=1 \
    persist.camera.override_enable=true \
    persist.camera.override_preview_hdr_support=false \
    persist.sys.camera.private.log.enable=debug,pre,mp \
    persist.sys.feature.localhdr_version=2 \
    persist.sys.feature.support.edrlistener=true \
    persist.sys.feature.uhdr.support=true \
    persist.vendor.camera.privapp.list=com.oplus.camera \
    ro.build.version.oplus.api=38 \
    ro.build.version.oplus.sub_api=50 \
    ro.camera.disableHeicUltraHDR=true \
    ro.camera.resultFmqSize=1048576 \
    ro.com.google.lens.oem_camera_package=com.oplus.camera \
    ro.com.google.lens.oem_image_package=com.oneplus.gallery \
    ro.oplus.camera.defercap.support=1 \
    ro.oplus.camera.defercap.all.quick.visible.support=1 \
    ro.oplus.camera.facing.front.need.disable.nfc=1 \
    ro.oplus.camera.speechassist=true \
    ro.oplus.system.camera.flashlight=com.oplus.motor.flashlight \
    ro.oplus.system.camera.name=com.oplus.camera

$(call soong_config_set,camera,target_ships_oplus_cam,true)
$(call soong_config_set,camera,allow_nonincreasing_timestamps,true)

$(call soong_config_set,camera,package_name,com.oplus.packageName)

$(call inherit-product, vendor/oplus/camera/infiniti/blobs/blobs-vendor.mk)

include vendor/oplus/camera/sepolicy/SEPolicy.mk
