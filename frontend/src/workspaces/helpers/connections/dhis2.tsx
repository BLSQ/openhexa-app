import dhis2Icon from "public/images/dhis2.svg";
import { ConnectionFormProps } from "./utils";
import SecretField from "./SecretField";
import { useTranslation } from "next-i18next";
import Field from "core/components/forms/Field/Field";

function DHIS2Form({ form, editing }: ConnectionFormProps) {
  const { t } = useTranslation();

  return (
    <>
      <div className="col-span-2">
        <Field
          onChange={form.handleInputChange}
          value={form.formData.url}
          name="url"
          type="url"
          required
          description={t(
            "The base URL of the DHIS2 server, without the /api suffix.",
          )}
          placeholder="https://play.dhis2.org/2.35.3"
          label={t("URL")}
          fullWidth
        />
      </div>

      <Field
        onChange={form.handleInputChange}
        value={form.formData.username}
        name="username"
        label={t("Username")}
        placeholder="admin"
        required
        fullWidth
      />

      <SecretField
        form={form}
        editing={editing}
        name="password"
        label={t("Password")}
        placeholder="district"
        required
      />
    </>
  );
}

export default {
  label: "DHIS2 Instance",
  color: "bg-pink-300",
  iconSrc: dhis2Icon,
  Form: DHIS2Form,
  fields: [
    { code: "url", name: "URL", required: true },
    { code: "username", name: "Username", required: true },
    { code: "password", secret: true, name: "Password", required: true },
  ],
};
