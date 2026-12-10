import gcsIcon from "public/images/gcs.svg";
import { ConnectionFormProps } from "./utils";
import SecretField from "./SecretField";
import { useTranslation } from "next-i18next";
import Field from "core/components/forms/Field/Field";
import Title from "core/components/Title";

function GCSBucketForm({ form, editing }: ConnectionFormProps) {
  const { t } = useTranslation();

  return (
    <>
      <Field
        onChange={form.handleInputChange}
        value={form.formData.bucket_name}
        name="bucket_name"
        label={t("Bucket name")}
        placeholder="hexa-my-bucket"
        required
        fullWidth
      />
      <div className="col-span-2">
        <Title level={6}>{t("Credentials")}</Title>
        <p className="text-sm text-gray-500">
          {t("The credentials are required and have to be in JSON format")}
        </p>
      </div>
      <SecretField
        form={form}
        editing={editing}
        required
        multiline
        className="col-span-2"
        name="service_account_key"
        label={t("Service Account Key")}
        help={t("The service account key in JSON format")}
      />
    </>
  );
}

export default {
  label: "Google GCS Bucket",
  color: "bg-blue-200",
  iconSrc: gcsIcon,
  Form: GCSBucketForm,
  fields: [
    { code: "bucket_name", name: "Bucket name", required: true },
    {
      code: "service_account_key",
      name: "Service Account Key",
      required: true,
      secret: true,
    },
  ],
};
