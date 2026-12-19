import iasoIcon from "public/images/iaso.svg";
import { ConnectionFormProps } from "./utils";
import SecretField from "./SecretField";
import { useTranslation } from "next-i18next";
import Field from "core/components/forms/Field/Field";

function IASOForm({ form, editing }: ConnectionFormProps) {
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
          placeholder="https://iaso.bluesquare.org"
          label={t("Iaso Instance URL")}
          help={t("The base url to access the Iaso instance.")}
          fullWidth
        />
      </div>

      <Field
        onChange={form.handleInputChange}
        value={form.formData.username}
        name="username"
        label={t("Username")}
        required
        fullWidth
      />

      <SecretField
        form={form}
        editing={editing}
        name="password"
        label={t("Password")}
        required
      />
    </>
  );
}

export default {
  label: "IASO Account",
  color: "bg-green-300",
  iconSrc: iasoIcon,
  Form: IASOForm,
  fields: [
    { code: "url", name: "IASO Instance URL", required: true },
    { code: "username", name: "Username", required: true },
    { code: "password", secret: true, name: "Password", required: true },
  ],
};
